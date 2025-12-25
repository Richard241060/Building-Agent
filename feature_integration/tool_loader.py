"""
Tool Loader Module - WITH MULTI-TOOL SUPPORT

Responsible for scanning and loading features as tools from MANIFEST.json files.
Supports both single-tool and multi-tool features.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

from .feature_tool import FeatureTool

logger = logging.getLogger(__name__)


class FeatureToolLoader:
    """Loads features as callable tools from the features directory."""

    def __init__(self, features_dir: Path):
        """
        Initialize the FeatureToolLoader.

        Args:
            features_dir: Path to the features directory
        """
        self.features_dir = Path(features_dir)
        self.loaded_tools: Dict[str, FeatureTool] = {}

        if not self.features_dir.exists():
            logger.warning(f"Features directory does not exist: {self.features_dir}")

    def scan_and_load(self) -> Dict[str, FeatureTool]:
        """
        Scans features directory and loads all tool-type features.
        Supports both single-tool and multi-tool features.

        Returns:
            Dictionary of tool_name -> FeatureTool instances

        Raises:
            Exception: If critical errors occur during scanning
        """
        logger.info(f"Scanning features directory: {self.features_dir}")

        if not self.features_dir.exists():
            logger.error(f"Features directory not found: {self.features_dir}")
            return {}

        loaded_count = 0
        failed_count = 0

        for feature_dir in self.features_dir.iterdir():
            if not feature_dir.is_dir():
                continue

            manifest_path = feature_dir / "MANIFEST.json"
            if not manifest_path.exists():
                logger.debug(f"No MANIFEST.json in {feature_dir.name}, skipping")
                continue

            try:
                tools = self.load_feature_tools(manifest_path)
                for tool in tools:
                    # Skip duplicates
                    if tool.name in self.loaded_tools:
                        logger.debug(f"  Skipping duplicate: {tool.name}")
                        continue
                    self.loaded_tools[tool.name] = tool
                    loaded_count += 1
                    logger.info(f"✓ Loaded tool: {tool.name}")
            except Exception as e:
                failed_count += 1
                logger.error(f"✗ Failed to load tools from {feature_dir.name}: {e}")

        logger.info(
            f"Tool loading complete: {loaded_count} loaded, {failed_count} failed"
        )
        return self.loaded_tools

    def load_feature_tools(self, manifest_path: Path) -> List[FeatureTool]:
        """
        Loads tool(s) from a feature MANIFEST.json.
        
        Supports two formats:
        1. Single tool: {"tool_schema": {...}, "execution": {...}}
        2. Multiple tools: {"tools": [{...}, {...}]}

        Args:
            manifest_path: Path to the MANIFEST.json file

        Returns:
            List of FeatureTool instances (may be empty if not a tool feature)

        Raises:
            FileNotFoundError: If manifest file doesn't exist
            json.JSONDecodeError: If manifest is invalid JSON
            KeyError: If required fields are missing
            ValueError: If manifest format is invalid
        """
        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest not found: {manifest_path}")

        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest_data = json.load(f)

        # Check if this is a tool-type feature
        feature_type = manifest_data.get("type", "")
        if feature_type != "tool":
            logger.debug(
                f"Feature {manifest_data.get('feature_name')} is not a tool (type={feature_type})"
            )
            return []

        feature_dir = manifest_path.parent

        # Determine if single-tool or multi-tool format
        if "tools" in manifest_data:
            # Multi-tool format
            return self._load_multi_tool_feature(manifest_data, feature_dir)
        elif "tool_schema" in manifest_data:
            # Single-tool format
            tool = self._load_single_tool_feature(manifest_data, feature_dir)
            return [tool] if tool else []
        else:
            raise ValueError(
                f"Manifest must contain either 'tool_schema' or 'tools' field"
            )

    def _load_single_tool_feature(
        self, manifest_data: Dict, feature_dir: Path
    ) -> Optional[FeatureTool]:
        """
        Load a single-tool feature.
        
        Format:
        {
            "feature_name": "calculator",
            "type": "tool",
            "tool_schema": {...},
            "execution": {...}
        }
        """
        # Validate single-tool format
        self._validate_single_tool_manifest(manifest_data)
        
        # Create FeatureTool instance
        tool = FeatureTool(manifest_data, feature_dir)
        return tool

    def _load_multi_tool_feature(
        self, manifest_data: Dict, feature_dir: Path
    ) -> List[FeatureTool]:
        """
        Load a multi-tool feature.
        
        Format:
        {
            "feature_name": "filesystem_tools",
            "type": "tool",
            "tools": [
                {
                    "name": "list_directory",
                    "description": "...",
                    "entry_point": "path/to/file.py",  # Optional per-tool entry_point
                    "parameters": {...}
                },
                ...
            ],
            "entry_point": "src.module:Class"  # Optional global fallback
        }
        """
        tools_list = []
        feature_name = manifest_data.get("feature_name", "unknown")
        global_entry_point = manifest_data.get("entry_point", "")
        
        # Parse global entry_point as fallback
        if global_entry_point and ":" in global_entry_point:
            # Format: "module.path:ClassName"
            module_path_str, global_class_name = global_entry_point.split(":", 1)
            global_module_path = module_path_str.replace(".", "/") + ".py"
        elif global_entry_point:
            # Already a file path
            global_module_path = global_entry_point
            global_class_name = None
        else:
            global_module_path = None
            global_class_name = None

        for tool_def in manifest_data.get("tools", []):
            try:
                # Check for tool-specific entry_point
                tool_entry_point = tool_def.get("entry_point")
                
                if tool_entry_point:
                    # Use tool-specific entry_point
                    if ":" in tool_entry_point:
                        module_path_str, class_name = tool_entry_point.split(":", 1)
                        module_path = module_path_str.replace(".", "/") + ".py"
                    else:
                        module_path = tool_entry_point
                        class_name = None  # Function-based tool
                else:
                    # Use global entry_point
                    module_path = global_module_path
                    class_name = global_class_name
                
                # Create individual manifest for each tool
                individual_manifest = {
                    "feature_name": feature_name,  # Keep parent feature name
                    "version": manifest_data.get("version", "1.0"),
                    "type": "tool",
                    "category": manifest_data.get("category"),  # Inherit parent category
                    "description": tool_def.get("description", ""),
                    "tool_schema": {
                        "name": tool_def["name"],
                        "description": tool_def.get("description", ""),
                        "parameters": tool_def.get("parameters", {})
                    },
                    "execution": {
                        "entry_point": module_path,
                        "class": class_name or "Function",  # Dummy class for functions
                        "method": tool_def["name"]
                    }
                }
                
                # Validate and create tool
                self._validate_single_tool_manifest(individual_manifest)
                tool = FeatureTool(individual_manifest, feature_dir)
                tools_list.append(tool)
                
            except Exception as e:
                logger.error(f"Failed to load tool {tool_def.get('name')}: {e}")
        
        return tools_list

    def _validate_single_tool_manifest(self, manifest_data: Dict) -> None:
        """
        Validates a single-tool manifest for required fields.

        Args:
            manifest_data: Parsed manifest dictionary

        Raises:
            KeyError: If required fields are missing
            ValueError: If field values are invalid
        """
        required_fields = ["feature_name", "version", "type", "tool_schema", "execution"]

        for field in required_fields:
            if field not in manifest_data:
                raise KeyError(f"Missing required field in manifest: {field}")

        # Validate tool_schema
        tool_schema = manifest_data["tool_schema"]
        required_schema_fields = ["name", "description", "parameters"]

        for field in required_schema_fields:
            if field not in tool_schema:
                raise KeyError(f"Missing required field in tool_schema: {field}")

        # Validate execution
        execution = manifest_data["execution"]
        required_execution_fields = ["entry_point", "method"]

        for field in required_execution_fields:
            if field not in execution:
                raise KeyError(f"Missing required field in execution: {field}")

        # Validate parameters schema
        parameters = tool_schema["parameters"]
        if parameters.get("type") != "object":
            raise ValueError("Parameters type must be 'object'")

        if "properties" not in parameters:
            raise ValueError("Parameters must have 'properties' field")

    def reload_tool(self, tool_name: str) -> Optional[FeatureTool]:
        """
        Reloads a specific tool (useful for development).

        Args:
            tool_name: Name of the tool to reload

        Returns:
            Reloaded FeatureTool instance or None if not found
        """
        if tool_name not in self.loaded_tools:
            logger.warning(f"Tool {tool_name} not found in loaded tools")
            return None

        tool = self.loaded_tools[tool_name]
        manifest_path = tool.feature_dir / "MANIFEST.json"

        try:
            reloaded_tools = self.load_feature_tools(manifest_path)
            
            # Find the specific tool
            for reloaded_tool in reloaded_tools:
                if reloaded_tool.name == tool_name:
                    self.loaded_tools[tool_name] = reloaded_tool
                    logger.info(f"✓ Reloaded tool: {tool_name}")
                    return reloaded_tool
        except Exception as e:
            logger.error(f"✗ Failed to reload tool {tool_name}: {e}")

        return None

    def get_tool(self, tool_name: str) -> Optional[FeatureTool]:
        """
        Gets a loaded tool by name.

        Args:
            tool_name: Name of the tool

        Returns:
            FeatureTool instance or None if not found
        """
        return self.loaded_tools.get(tool_name)

    def get_all_tools(self) -> Dict[str, FeatureTool]:
        """
        Gets all loaded tools.

        Returns:
            Dictionary of tool_name -> FeatureTool instances
        """
        return self.loaded_tools.copy()

    def get_tool_names(self) -> List[str]:
        """
        Gets list of all loaded tool names.

        Returns:
            List of tool names
        """
        return list(self.loaded_tools.keys())
