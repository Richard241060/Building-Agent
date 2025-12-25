"""Plugin manager for coordinating plugin system operations."""

from typing import Dict, List, Optional, Any, Set
from pathlib import Path
import logging

from .plugin_base import PluginBase
from .plugin_registry import PluginRegistry
from .plugin_loader import PluginLoader

# Hot-reload support
try:
    from .hot_reload import ReloadCoordinator
    HOT_RELOAD_AVAILABLE = True
except ImportError:
    HOT_RELOAD_AVAILABLE = False
    ReloadCoordinator = None

from .exceptions import (
    PluginError,
    PluginNotFoundError,
    PluginDependencyError,
    PluginLoadError,
)

class PluginManager:
    """Manager for coordinating plugin operations."""

    def __init__(self, plugin_directory: Optional[Path] = None):
        """Initialize plugin manager.

        Args:
            plugin_directory: Optional directory to load plugins from.
        """
        self.registry = PluginRegistry()
        self.loader = PluginLoader()
        self.plugin_directory = plugin_directory
        self._context: Dict[str, Any] = {}
        self._dependency_graph: Dict[str, Set[str]] = {}
        self.logger = logging.getLogger(__name__)
        # Hot-reload components
        self.reload_coordinator = None
        self._hot_reload_active = False


    def load_plugin(self, file_path: Path) -> PluginBase:
        """Load a single plugin from file.

        Args:
            file_path: Path to plugin file.

        Returns:
            Loaded plugin instance.

        Raises:
            PluginLoadError: If plugin cannot be loaded.
        """
        plugin = self.loader.load_from_file(file_path)
        self.registry.register(plugin)
        self._update_dependency_graph(plugin)
        self.logger.info(f"Loaded plugin: {plugin.get_name()}")
        return plugin

    def load_plugins(self, directory: Optional[Path] = None) -> List[PluginBase]:
        """Load all plugins from directory.

        Args:
            directory: Optional directory path. Uses default if not provided.

        Returns:
            List of loaded plugins.
        """
        load_dir = directory or self.plugin_directory
        if load_dir is None:
            raise PluginError("No plugin directory specified")

        plugins = self.loader.load_from_directory(load_dir)

        for plugin in plugins:
            self.registry.register(plugin)
            self._update_dependency_graph(plugin)

        self.logger.info(f"Loaded {len(plugins)} plugins from {load_dir}")
        return plugins

    def unload_plugin(self, name: str) -> None:
        """Unload a plugin.

        Args:
            name: Plugin name to unload.
        """
        plugin = self.registry.get(name)
        if plugin is None:
            raise PluginNotFoundError(
                f"Plugin '{name}' not found",
                plugin_name=name
            )

        if plugin.is_initialized():
            plugin.shutdown()

        self.registry.unregister(name)
        self._remove_from_dependency_graph(name)
        self.logger.info(f"Unloaded plugin: {name}")

    def get_plugin(self, name: str) -> Optional[PluginBase]:
        """Get a plugin by name.

        Args:
            name: Plugin name.

        Returns:
            Plugin instance or None.
        """
        return self.registry.get(name)

    def get_all_plugins(self) -> Dict[str, PluginBase]:
        """Get all registered plugins.

        Returns:
            Dictionary of plugin name to plugin instance.
        """
        return self.registry.get_all()

    def enable_plugin(self, name: str) -> None:
        """Enable a plugin.

        Args:
            name: Plugin name to enable.
        """
        self.registry.enable(name)
        self.logger.info(f"Enabled plugin: {name}")

    def disable_plugin(self, name: str) -> None:
        """Disable a plugin.

        Args:
            name: Plugin name to disable.
        """
        plugin = self.registry.get(name)
        if plugin and plugin.is_initialized():
            plugin.shutdown()

        self.registry.disable(name)
        self.logger.info(f"Disabled plugin: {name}")

    def initialize_plugin(self, name: str, context: Optional[Dict[str, Any]] = None) -> None:
        """Initialize a plugin.

        Args:
            name: Plugin name to initialize.
            context: Optional initialization context.

        Raises:
            PluginNotFoundError: If plugin not found.
            PluginDependencyError: If dependencies not met.
        """
        plugin = self.registry.get(name)
        if plugin is None:
            raise PluginNotFoundError(
                f"Plugin '{name}' not found",
                plugin_name=name
            )

        if not self._check_dependencies(name):
            raise PluginDependencyError(
                f"Dependencies not met for plugin '{name}'",
                plugin_name=name
            )

        init_context = context or self._context
        plugin.set_context(init_context)
        plugin.initialize(init_context)
        self.logger.info(f"Initialized plugin: {name}")

    def initialize_all(self, context: Optional[Dict[str, Any]] = None) -> None:
        """Initialize all enabled plugins.

        Args:
            context: Optional initialization context.
        """
        enabled_plugins = self.registry.get_enabled()

        enabled_plugins.sort(
            key=lambda p: p.metadata.priority,
            reverse=True
        )

        for plugin in enabled_plugins:
            try:
                self.initialize_plugin(plugin.get_name(), context)
            except Exception as e:
                self.logger.error(
                    f"Failed to initialize plugin {plugin.get_name()}: {str(e)}"
                )

    def shutdown_all(self) -> None:
        """Shutdown all initialized plugins."""
        for plugin in self.registry.get_all().values():
            if plugin.is_initialized():
                try:
                    plugin.shutdown()
                    self.logger.info(f"Shutdown plugin: {plugin.get_name()}")
                except Exception as e:
                    self.logger.error(
                        f"Error shutting down plugin {plugin.get_name()}: {str(e)}"
                    )

    def execute_plugin(self, name: str, *args, **kwargs) -> Any:
        """Execute a plugin's main functionality.

        Args:
            name: Plugin name to execute.
            *args: Positional arguments.
            **kwargs: Keyword arguments.

        Returns:
            Plugin execution result.

        Raises:
            PluginNotFoundError: If plugin not found.
        """
        plugin = self.registry.get(name)
        if plugin is None:
            raise PluginNotFoundError(
                f"Plugin '{name}' not found",
                plugin_name=name
            )

        if not plugin.is_initialized():
            self.initialize_plugin(name)

        return plugin.execute(*args, **kwargs)

    def set_context(self, context: Dict[str, Any]) -> None:
        """Set global plugin context.

        Args:
            context: Global context dictionary.
        """
        self._context = context

    def _update_dependency_graph(self, plugin: PluginBase) -> None:
        """Update dependency graph with plugin dependencies.

        Args:
            plugin: Plugin to add to graph.
        """
        name = plugin.get_name()
        dependencies = set(plugin.metadata.dependencies)
        self._dependency_graph[name] = dependencies

    def _remove_from_dependency_graph(self, name: str) -> None:
        """Remove plugin from dependency graph.

        Args:
            name: Plugin name to remove.
        """
        if name in self._dependency_graph:
            del self._dependency_graph[name]

    def _check_dependencies(self, name: str) -> bool:
        """Check if plugin dependencies are met.
        
        Args:
            name: Plugin name to check.
            
        Returns:
            True if dependencies met, False otherwise.
        """
        plugin = self.registry.get(name)
        if not plugin:
            return False
        
        dependencies = plugin.metadata.dependencies
        if not dependencies:
            return True
        
        for dep in dependencies:
            if not self.registry.is_registered(dep):
                return False
            if not self.registry.is_enabled(dep):
                return False
                
        return True


    def start_hot_reload(self, status_callback=None):
        """Start hot-reload file watching."""
        if not HOT_RELOAD_AVAILABLE:
            self.logger.warning("Hot-reload not available (watchdog missing)")
            return False
        if self._hot_reload_active:
            self.logger.warning("Hot-reload already active")
            return False
        try:
            if self.reload_coordinator is None:
                self.reload_coordinator = ReloadCoordinator(self)
            self.reload_coordinator.start(
                Path(self.plugin_directory),
                status_callback
            )
            self._hot_reload_active = True
            self.logger.info("Hot-reload started")
            return True
        except Exception as e:
            self.logger.error(f"Hot-reload start failed: {e}")
            return False
    
    def stop_hot_reload(self):
        """Stop hot-reload file watching."""
        if not self._hot_reload_active:
            return
        if self.reload_coordinator:
            self.reload_coordinator.stop()
        self._hot_reload_active = False
        self.logger.info("Hot-reload stopped")
    
    def reload_plugin(self, plugin_name):
        """Reload a plugin manually."""
        plugin = self.registry.get(plugin_name)
        if not plugin:
            self.logger.error(f"Plugin not found: {plugin_name}")
            return False
        try:
            from .hot_reload.reloader import PluginReloader
            reloader = PluginReloader()
            file_path = Path(self.plugin_directory) / plugin_name / "plugin.py"
            if not file_path.exists():
                file_path = Path(self.plugin_directory) / f"{plugin_name}.py"
            new_plugin = reloader.reload_plugin(plugin_name, plugin, file_path)
            if new_plugin:
                self.registry.unregister(plugin_name)
                self.registry.register(new_plugin)
                if plugin.is_enabled():
                    new_plugin.enable()
                self.logger.info(f"Plugin reloaded: {plugin_name}")
                return True
        except Exception as e:
            self.logger.error(f"Reload failed: {e}")
        return False
    
    def is_hot_reload_active(self):
        """Check if hot-reload is active."""
        return self._hot_reload_active

    def get_plugin_count(self) -> int:
        """Get total number of registered plugins.

        Returns:
            Number of registered plugins.
        """
        return self.registry.count()
