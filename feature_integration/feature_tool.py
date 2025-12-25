"""
Feature Tool Module

Wraps feature code as BaseTool compatible tool for use with BA and LLM tool calling.
"""

import importlib.util
import logging
import sys
import traceback
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class FeatureTool:
    """
    Wraps a feature as a callable tool.

    This class loads feature code dynamically and provides a standardized
    interface for execution compatible with tool calling systems.
    """

    def __init__(self, manifest: Dict[str, Any], feature_dir: Path):
        """
        Initialize the FeatureTool.

        Args:
            manifest: Parsed MANIFEST.json data
            feature_dir: Path to the feature directory
        """
        self.manifest = manifest
        self.feature_dir = Path(feature_dir)
        self._module = None
        self._instance = None

        # Extract tool information
        self.name = manifest["tool_schema"]["name"]
        self.description = manifest["tool_schema"]["description"]
        self.parameters = manifest["tool_schema"]["parameters"]
        self.category = manifest.get("category")  # Feature-level category
        self.feature_name = manifest.get("feature_name", "")  # Feature name

        # Extract execution information
        self.entry_point = manifest["execution"]["entry_point"]
        self.class_name = manifest["execution"]["class"]
        self.method_name = manifest["execution"]["method"]

        logger.debug(f"Initialized FeatureTool: {self.name}")

    def execute(self, **kwargs) -> Dict[str, Any]:
        """
        Execute the feature's method with given parameters.

        Args:
            **kwargs: Parameters to pass to the feature method

        Returns:
            Dictionary with execution result:
            {
                "success": bool,
                "result": Any,
                "error": Optional[str]
            }

        Raises:
            Exception: If execution fails critically
        """
        try:
            # Validate parameters
            validation_error = self._validate_parameters(kwargs)
            if validation_error:
                return {
                    "success": False,
                    "result": None,
                    "error": f"Parameter validation failed: {validation_error}",
                }

            # Load module if not loaded
            if self._module is None:
                self._load_module()

            # Get class instance if not instantiated
            if self._instance is None:
                self._instantiate_class()

            # Get method
            method = getattr(self._instance, self.method_name)

            # Execute method
            result = method(**kwargs)

            return {"success": True, "result": result, "error": None}

        except Exception as e:
            error_msg = f"Execution failed: {str(e)}"
            logger.error(f"{error_msg}\n{traceback.format_exc()}")
            return {"success": False, "result": None, "error": error_msg}

    def _load_module(self) -> None:
        """
        Dynamically loads the feature module AS PART OF ITS PACKAGE.
        
        This allows relative imports (from .xyz import) to work correctly.

        Raises:
            FileNotFoundError: If entry point file doesn't exist
            ImportError: If module can't be imported
        """
        module_path = self.feature_dir / self.entry_point
        if not module_path.exists():
            raise FileNotFoundError(f"Entry point not found: {module_path}")

        # CRITICAL: Add FEATURES directory to sys.path (not feature_dir!)
        # This allows package-relative imports to work
        features_parent = self.feature_dir.parent  # E:/Building_Agent/features
        if str(features_parent) not in sys.path:
            sys.path.insert(0, str(features_parent))
            logger.debug(f"Added to sys.path: {features_parent}")
        
        # Also add feature directory for backward compatibility
        feature_parent = str(self.feature_dir)
        if feature_parent not in sys.path:
            sys.path.insert(0, feature_parent)
            logger.debug(f"Added to sys.path: {feature_parent}")

        # Build proper package-aware module name
        # E.g., "filesystem_tools.src.filesystem_wrapper"
        feature_name = self.feature_dir.name
        entry_parts = Path(self.entry_point).parts
        
        if len(entry_parts) > 1:
            # Has subdirectory (e.g., "src/filesystem_wrapper.py")
            # Build: "filesystem_tools.src.filesystem_wrapper"
            package_parts = [feature_name] + list(entry_parts[:-1])
            module_base = '.'.join(package_parts)
            module_file = entry_parts[-1].replace('.py', '')
            module_name = f"{module_base}.{module_file}"
        else:
            # Direct file (e.g., "calculator.py")
            # Build: "calculator_feature.calculator"
            module_file = entry_parts[0].replace('.py', '')
            module_name = f"{feature_name}.{module_file}"

        logger.debug(f"Loading as package-aware module: {module_name}")

        # Try package-aware import first
        try:
            # Check if parent package exists
            parent_parts = module_name.rsplit('.', 1)[0].split('.')
            
            # Import parent packages first
            current_package = parent_parts[0]
            __import__(current_package)
            
            for part in parent_parts[1:]:
                current_package += f".{part}"
                try:
                    __import__(current_package)
                except ImportError:
                    # Package doesn't exist, that's ok
                    pass
            
            # Now import the actual module
            self._module = __import__(module_name, fromlist=[''])
            logger.debug(f"✓ Loaded as package: {module_name}")
            
        except ImportError as e:
            # Fallback to file-based loading
            logger.debug(f"Package import failed ({e}), trying file-based loading")
            
            # Create unique module name to avoid conflicts
            module_name_fallback = f"feature_{self.name}_{self.feature_dir.name}"
            
            spec = importlib.util.spec_from_file_location(module_name_fallback, module_path)
            if spec is None or spec.loader is None:
                raise ImportError(f"Failed to load module spec from {module_path}")

            self._module = importlib.util.module_from_spec(spec)
            sys.modules[module_name_fallback] = self._module
            spec.loader.exec_module(self._module)
            
            logger.debug(f"✓ Loaded as standalone: {module_name_fallback}")

    def _instantiate_class(self) -> None:
        """
        Instantiates the feature class or gets function reference.

        Raises:
            AttributeError: If class/function doesn't exist in module
            TypeError: If class can't be instantiated
        """
        if self._module is None:
            raise RuntimeError("Module not loaded, call _load_module() first")

        # Try to get class/function from module
        import inspect
        
        try:
            feature_obj = getattr(self._module, self.class_name)
        except AttributeError:
            # If class_name not found, try method_name (for function-based tools)
            feature_obj = getattr(self._module, self.method_name)
        
        # Check if it's a class or function
        if inspect.isclass(feature_obj):
            # It's a class - instantiate it
            self._instance = feature_obj()
            logger.debug(f"Instantiated class: {self.class_name}")
        elif callable(feature_obj):
            # It's a function - store it directly as callable
            self._instance = type('FunctionWrapper', (), {self.method_name: staticmethod(feature_obj)})()
            logger.debug(f"Wrapped function: {self.method_name}")
        else:
            raise TypeError(f"{self.class_name} is neither a class nor a callable")

    def _validate_parameters(self, kwargs: Dict[str, Any]) -> Optional[str]:
        """
        Validates parameters against the schema.
        AUTO-CORRECTS common LLM formatting errors for resilience.

        Args:
            kwargs: Parameters to validate

        Returns:
            Error message if validation fails, None if valid
        """
        properties = self.parameters.get("properties", {})
        required = self.parameters.get("required", [])
        
        # AUTO-CORRECT: Remove None values for optional parameters
        keys_to_remove = []
        for param_name, param_value in kwargs.items():
            if param_name not in required and param_value is None:
                keys_to_remove.append(param_name)
                logger.debug(f"Auto-removed optional None parameter: {param_name}")
        
        for key in keys_to_remove:
            del kwargs[key]

        # Check required parameters
        for param in required:
            if param not in kwargs:
                return f"Missing required parameter: {param}"

        # Check parameter types and AUTO-CORRECT
        for param_name, param_value in list(kwargs.items()):
            if param_name not in properties:
                return f"Unknown parameter: {param_name}"

            param_schema = properties[param_name]
            expected_type = param_schema.get("type")
            
            # AUTO-CORRECT: String → Object
            if expected_type == "object" and isinstance(param_value, str):
                # Try to parse as JSON first
                try:
                    import json
                    parsed = json.loads(param_value)
                    if isinstance(parsed, dict):
                        kwargs[param_name] = parsed
                        logger.debug(f"Auto-corrected {param_name}: JSON string → object")
                        param_value = kwargs[param_name]
                    else:
                        raise ValueError("Not a dict")
                except (json.JSONDecodeError, ValueError):
                    # Try to parse key=value pairs (e.g., "topic='test', max=5")
                    try:
                        # Simple parser for key="value" or key=value pairs
                        pairs = {}
                        # Split by commas, but be careful with quoted strings
                        parts = [p.strip() for p in param_value.split(',')]
                        for part in parts:
                            if '=' in part:
                                key, value = part.split('=', 1)
                                key = key.strip()
                                value = value.strip().strip('"\'')
                                # Try to convert to appropriate type
                                try:
                                    # Try int
                                    pairs[key] = int(value)
                                except ValueError:
                                    try:
                                        # Try float
                                        pairs[key] = float(value)
                                    except ValueError:
                                        # Keep as string
                                        pairs[key] = value
                        if pairs:
                            kwargs[param_name] = pairs
                            logger.debug(f"Auto-corrected {param_name}: key=value string → object")
                            param_value = kwargs[param_name]
                        else:
                            raise ValueError("Could not parse as object")
                    except Exception as e:
                        logger.warning(f"Could not auto-correct {param_name} to object: {e}")
                        # Leave as-is, will fail validation
            
            # AUTO-CORRECT: String → Array
            if expected_type == "array" and isinstance(param_value, str):
                # Try to parse as JSON first (e.g., '["url1", "url2"]')
                try:
                    import json
                    parsed = json.loads(param_value)
                    if isinstance(parsed, list):
                        kwargs[param_name] = parsed
                        logger.debug(f"Auto-corrected {param_name}: JSON string → array")
                        param_value = kwargs[param_name]
                    else:
                        raise ValueError("Not a list")
                except (json.JSONDecodeError, ValueError):
                    # Not JSON, try comma-separated
                    if "," in param_value:
                        # Split by comma and clean whitespace
                        kwargs[param_name] = [url.strip() for url in param_value.split(",")]
                        logger.debug(f"Auto-corrected {param_name}: comma-separated string → array")
                    else:
                        # Convert single string to array
                        kwargs[param_name] = [param_value]
                        logger.debug(f"Auto-corrected {param_name}: string → array")
                    param_value = kwargs[param_name]
            
            # AUTO-CORRECT: Empty string → None for optional params
            if param_value == "" and param_name not in required:
                del kwargs[param_name]
                logger.debug(f"Auto-removed empty optional parameter: {param_name}")
                continue

            # Basic type checking
            if not self._check_type(param_value, expected_type):
                return f"Parameter {param_name} has wrong type. Expected: {expected_type}, Got: {type(param_value).__name__}"

            # Check enum values if specified
            if "enum" in param_schema:
                if param_value not in param_schema["enum"]:
                    return f"Parameter {param_name} must be one of {param_schema['enum']}, got: {param_value}"

        return None

    def _check_type(self, value: Any, expected_type: str) -> bool:
        """
        Checks if value matches expected JSON schema type.

        Args:
            value: Value to check
            expected_type: Expected type from JSON schema

        Returns:
            True if type matches, False otherwise
        """
        type_mapping = {
            "string": str,
            "number": (int, float),
            "integer": int,
            "boolean": bool,
            "array": list,
            "object": dict,
            "null": type(None),
        }

        expected_python_type = type_mapping.get(expected_type)
        if expected_python_type is None:
            return True  # Unknown type, allow it

        return isinstance(value, expected_python_type)

    def get_description(self) -> str:
        """
        Returns tool description from manifest.

        Returns:
            Tool description string
        """
        return self.description

    def get_parameters(self) -> Dict[str, Any]:
        """
        Returns parameter schema from manifest.

        Returns:
            Parameter schema dictionary
        """
        return self.parameters.copy()

    def get_schema(self) -> Dict[str, Any]:
        """
        Returns complete tool schema for LLM tool calling.

        Returns:
            Tool schema dictionary in OpenAI function calling format
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def reload(self) -> None:
        """
        Reloads the module and class (useful for development).
        """
        self._module = None
        self._instance = None
        logger.info(f"Reloaded tool: {self.name}")

    def __repr__(self) -> str:
        """String representation of the tool."""
        return f"FeatureTool(name={self.name}, description={self.description[:50]}...)"

    def __str__(self) -> str:
        """User-friendly string representation."""
        return f"Tool: {self.name}"