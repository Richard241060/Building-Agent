"""
Plugin reloader with state preservation.

Handles the actual plugin reload operation, including module unloading,
state preservation, and error recovery.
"""

import sys
import importlib
import logging
from pathlib import Path
from typing import Optional, Any, Dict

from .state_preserver import StatePreserver
from .exceptions import ReloadFailedError


logger = logging.getLogger(__name__)


class PluginReloader:
    """
    Handles plugin reload operations with state preservation.

    Features:
    - Safe module unloading from sys.modules
    - State preservation across reloads
    - Graceful error handling
    - Plugin initialization/shutdown coordination
    """

    def __init__(self):
        """Initialize the plugin reloader."""
        self.state_preserver = StatePreserver()
        self.reload_count: Dict[str, int] = {}

    def reload_plugin(
        self,
        plugin_name: str,
        plugin_instance: Any,
        file_path: Path,
        plugin_class: type,
        context: Any = None
    ) -> Optional[Any]:
        """
        Reload a plugin with state preservation.

        Args:
            plugin_name: Name of the plugin to reload
            plugin_instance: Current plugin instance
            file_path: Path to plugin file
            plugin_class: Plugin class type
            context: Context to pass to plugin initialization

        Returns:
            New plugin instance on success, None on failure

        Raises:
            ReloadFailedError: If reload fails critically
        """
        logger.info(f"Starting reload for plugin: {plugin_name}")

        saved_state = None
        was_initialized = False
        was_enabled = False

        try:
            # 1. Save current state
            logger.debug(f"Saving state for plugin: {plugin_name}")
            saved_state = self.state_preserver.save_state(plugin_instance)

            # 2. Check plugin status
            if hasattr(plugin_instance, 'is_initialized'):
                was_initialized = plugin_instance.is_initialized()
            if hasattr(plugin_instance, 'is_enabled'):
                was_enabled = plugin_instance.is_enabled()

            # 3. Shutdown old plugin gracefully
            if was_initialized and hasattr(plugin_instance, 'shutdown'):
                logger.debug(f"Shutting down plugin: {plugin_name}")
                try:
                    plugin_instance.shutdown()
                except Exception as e:
                    logger.warning(
                        f"Error during plugin shutdown: {e}",
                        exc_info=True
                    )

            # 4. Unload module from sys.modules
            self._unload_module(plugin_name)

            # 5. Load new module and create instance
            logger.debug(f"Loading new version of plugin: {plugin_name}")
            new_plugin = self._load_plugin(
                plugin_name,
                file_path,
                plugin_class
            )

            if new_plugin is None:
                raise ReloadFailedError(
                    plugin_name,
                    "Failed to load new plugin version"
                )

            # 6. Restore state (if possible)
            if saved_state:
                logger.debug(f"Restoring state for plugin: {plugin_name}")
                self.state_preserver.restore_state(new_plugin, saved_state)

            # 7. Initialize new plugin
            if context and hasattr(new_plugin, 'initialize'):
                logger.debug(f"Initializing plugin: {plugin_name}")
                try:
                    new_plugin.initialize(context)
                except Exception as e:
                    logger.error(
                        f"Error during plugin initialization: {e}",
                        exc_info=True
                    )
                    raise

            # 8. Re-enable if was enabled
            if was_enabled and hasattr(new_plugin, 'enable'):
                logger.debug(f"Re-enabling plugin: {plugin_name}")
                try:
                    new_plugin.enable()
                except Exception as e:
                    logger.warning(
                        f"Error during plugin enable: {e}",
                        exc_info=True
                    )

            # Update reload count
            self.reload_count[plugin_name] = (
                self.reload_count.get(plugin_name, 0) + 1
            )

            logger.info(
                f"Successfully reloaded plugin: {plugin_name} "
                f"(reload #{self.reload_count[plugin_name]})"
            )

            return new_plugin

        except Exception as e:
            logger.error(
                f"Plugin reload failed for '{plugin_name}': {e}",
                exc_info=True
            )
            # Plugin stays unloaded on failure
            return None

    def _unload_module(self, plugin_name: str) -> None:
        """
        Unload a module and all its submodules from sys.modules.

        Args:
            plugin_name: Name of the plugin/module to unload
        """
        modules_to_remove = []

        # Find all modules related to this plugin
        for module_name in sys.modules:
            if module_name == plugin_name or module_name.startswith(
                f"{plugin_name}."
            ):
                modules_to_remove.append(module_name)

        # Remove modules
        for module_name in modules_to_remove:
            logger.debug(f"Unloading module: {module_name}")
            del sys.modules[module_name]

        if modules_to_remove:
            logger.info(
                f"Unloaded {len(modules_to_remove)} module(s) "
                f"for plugin: {plugin_name}"
            )

    def _load_plugin(
        self,
        plugin_name: str,
        file_path: Path,
        plugin_class: type
    ) -> Optional[Any]:
        """
        Load a plugin module and create an instance.

        Args:
            plugin_name: Name of the plugin
            file_path: Path to plugin file
            plugin_class: Expected plugin class type

        Returns:
            Plugin instance or None on failure
        """
        try:
            # Import the module
            spec = importlib.util.spec_from_file_location(
                plugin_name,
                file_path
            )

            if spec is None or spec.loader is None:
                logger.error(f"Failed to create module spec for: {file_path}")
                return None

            module = importlib.util.module_from_spec(spec)
            sys.modules[plugin_name] = module
            spec.loader.exec_module(module)

            # Find plugin class in module
            plugin_instance = None
            for item_name in dir(module):
                item = getattr(module, item_name)

                # Check if it's a class and subclass of plugin_class
                if (
                    isinstance(item, type) and
                    issubclass(item, plugin_class) and
                    item is not plugin_class
                ):
                    # Create instance
                    plugin_instance = item()
                    logger.debug(
                        f"Created plugin instance: {item_name} "
                        f"from {plugin_name}"
                    )
                    break

            if plugin_instance is None:
                logger.error(
                    f"No valid plugin class found in module: {plugin_name}"
                )
                return None

            return plugin_instance

        except Exception as e:
            logger.error(
                f"Failed to load plugin from {file_path}: {e}",
                exc_info=True
            )
            return None

    def get_reload_count(self, plugin_name: str) -> int:
        """
        Get the number of times a plugin has been reloaded.

        Args:
            plugin_name: Name of the plugin

        Returns:
            Number of reloads
        """
        return self.reload_count.get(plugin_name, 0)

    def reset_reload_count(self, plugin_name: str) -> None:
        """
        Reset the reload count for a plugin.

        Args:
            plugin_name: Name of the plugin
        """
        if plugin_name in self.reload_count:
            del self.reload_count[plugin_name]