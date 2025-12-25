"""Plugin loader for dynamic plugin loading."""

import importlib.util
import sys
from pathlib import Path
from typing import Optional, List, Type, Union
import inspect

from .plugin_base import PluginBase, PluginMetadata
from .exceptions import PluginLoadError, PluginValidationError


class PluginLoader:
    """Loader for dynamically loading plugins."""

    def __init__(self):
        """Initialize plugin loader."""
        self._loaded_modules: List[str] = []

    def load_from_file(self, file_path: Union[str, Path]) -> PluginBase:
        """Load a plugin from a Python file.

        Args:
            file_path: Path to plugin file (string or Path object).

        Returns:
            Loaded plugin instance.

        Raises:
            PluginLoadError: If plugin cannot be loaded.
        """
        # Convert to Path if string
        file_path = Path(file_path) if isinstance(file_path, str) else file_path
        
        if not file_path.exists():
            raise PluginLoadError(
                f"Plugin file not found: {file_path}"
            )

        if not file_path.suffix == ".py":
            raise PluginLoadError(
                f"Invalid plugin file extension: {file_path.suffix}"
            )

        try:
            module_name = file_path.stem
            spec = importlib.util.spec_from_file_location(module_name, file_path)

            if spec is None or spec.loader is None:
                raise PluginLoadError(
                    f"Cannot load module spec from {file_path}"
                )

            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)

            self._loaded_modules.append(module_name)

            # Find plugin class in module
            plugin_class = self._find_plugin_class(module)
            if plugin_class is None:
                raise PluginLoadError(
                    f"No plugin class found in {file_path}"
                )

            # Instantiate plugin
            return self._instantiate_plugin(plugin_class)

        except Exception as e:
            raise PluginLoadError(
                f"Failed to load plugin from {file_path}: {str(e)}"
            )

    def load_from_directory(self, directory: Union[str, Path]) -> List[PluginBase]:
        """Load all plugins from a directory.

        Args:
            directory: Path to directory containing plugins (string or Path object).

        Returns:
            List of loaded plugin instances.
        """
        # Convert to Path if string
        directory = Path(directory) if isinstance(directory, str) else directory
        
        if not directory.exists() or not directory.is_dir():
            raise PluginLoadError(
                f"Plugin directory not found: {directory}"
            )

        plugins = []
        
        # First, try to load plugins from subdirectories with manifest.json
        for subdir in directory.iterdir():
            if not subdir.is_dir():
                continue
            
            # Skip special directories
            if subdir.name.startswith("__") or subdir.name.startswith("."):
                continue
            
            # Check for manifest.json
            manifest_file = subdir / "manifest.json"
            if manifest_file.exists():
                # Look for plugin.py in the subdirectory
                plugin_file = subdir / "plugin.py"
                if plugin_file.exists():
                    try:
                        plugin = self.load_from_file(plugin_file)
                        plugins.append(plugin)
                        print(f"✅ Loaded plugin from {subdir.name}/plugin.py")
                    except PluginLoadError as e:
                        print(f"⚠️ Warning: {str(e)}")
        
        # Also support flat structure (*.py files directly in directory)
        for file_path in directory.glob("*.py"):
            if file_path.name.startswith("__"):
                continue

            try:
                plugin = self.load_from_file(file_path)
                plugins.append(plugin)
                print(f"✅ Loaded plugin from {file_path.name}")
            except PluginLoadError as e:
                print(f"⚠️ Warning: {str(e)}")

        return plugins

    def unload(self, module_name: str) -> None:
        """Unload a plugin module.

        Args:
            module_name: Name of module to unload.
        """
        if module_name in sys.modules:
            del sys.modules[module_name]
        
        # Always remove from loaded_modules list if present
        if module_name in self._loaded_modules:
            self._loaded_modules.remove(module_name)

    def _find_plugin_class(self, module) -> Optional[Type[PluginBase]]:
        """Find a plugin class in a module.

        Args:
            module: Python module to search.

        Returns:
            Plugin class or None if not found.
        """
        for name, obj in inspect.getmembers(module):
            if (inspect.isclass(obj) and
                issubclass(obj, PluginBase) and
                obj is not PluginBase):
                return obj
        return None

    def _instantiate_plugin(self, plugin_class: Type[PluginBase]) -> PluginBase:
        """Instantiate a plugin class.

        Args:
            plugin_class: Plugin class to instantiate.

        Returns:
            Plugin instance.

        Raises:
            PluginValidationError: If plugin is invalid.
        """
        try:
            # Try to instantiate the plugin
            # The plugin __init__ should set up metadata
            plugin_instance = plugin_class()
            
            # Verify the instance has metadata
            if not hasattr(plugin_instance, 'metadata'):
                raise PluginValidationError(
                    f"Plugin {plugin_class.__name__} missing metadata after initialization"
                )
            
            if not isinstance(plugin_instance.metadata, PluginMetadata):
                raise PluginValidationError(
                    f"Invalid metadata type for {plugin_class.__name__}"
                )
            
            return plugin_instance

        except Exception as e:
            raise PluginValidationError(
                f"Failed to instantiate plugin {plugin_class.__name__}: {str(e)}"
            )

    def get_loaded_modules(self) -> List[str]:
        """Get list of loaded module names.

        Returns:
            List of loaded module names.
        """
        return self._loaded_modules.copy()
