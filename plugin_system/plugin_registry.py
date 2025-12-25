"""Plugin registry for managing registered plugins."""

from typing import Dict, List, Optional, Set
from threading import Lock

from .plugin_base import PluginBase, PluginMetadata
from .exceptions import PluginNotFoundError, PluginConflictError


class PluginRegistry:
    """Registry for managing plugin instances."""

    def __init__(self):
        """Initialize plugin registry."""
        self._plugins: Dict[str, PluginBase] = {}
        self._metadata: Dict[str, PluginMetadata] = {}
        self._enabled: Set[str] = set()
        self._disabled: Set[str] = set()
        self._lock = Lock()

    def register(self, plugin: PluginBase) -> None:
        """Register a plugin.

        Args:
            plugin: Plugin instance to register.

        Raises:
            PluginConflictError: If plugin with same name already registered.
        """
        with self._lock:
            name = plugin.get_name()
            if name in self._plugins:
                raise PluginConflictError(
                    f"Plugin '{name}' is already registered",
                    plugin_name=name
                )

            self._plugins[name] = plugin
            self._metadata[name] = plugin.metadata

            if plugin.metadata.enabled:
                self._enabled.add(name)
            else:
                self._disabled.add(name)

    def unregister(self, name: str) -> None:
        """Unregister a plugin.

        Args:
            name: Plugin name to unregister.

        Raises:
            PluginNotFoundError: If plugin not found.
        """
        with self._lock:
            if name not in self._plugins:
                raise PluginNotFoundError(
                    f"Plugin '{name}' not found",
                    plugin_name=name
                )

            del self._plugins[name]
            del self._metadata[name]
            self._enabled.discard(name)
            self._disabled.discard(name)

    def get(self, name: str) -> Optional[PluginBase]:
        """Get a plugin by name.

        Args:
            name: Plugin name.

        Returns:
            Plugin instance or None if not found.
        """
        return self._plugins.get(name)

    def get_all(self) -> Dict[str, PluginBase]:
        """Get all registered plugins.

        Returns:
            Dictionary of plugin name to plugin instance.
        """
        with self._lock:
            return self._plugins.copy()

    def get_enabled(self) -> List[PluginBase]:
        """Get all enabled plugins.

        Returns:
            List of enabled plugin instances.
        """
        with self._lock:
            return [self._plugins[name] for name in self._enabled]

    def get_disabled(self) -> List[PluginBase]:
        """Get all disabled plugins.

        Returns:
            List of disabled plugin instances.
        """
        with self._lock:
            return [self._plugins[name] for name in self._disabled]

    def enable(self, name: str) -> None:
        """Enable a plugin.

        Args:
            name: Plugin name to enable.

        Raises:
            PluginNotFoundError: If plugin not found.
        """
        with self._lock:
            if name not in self._plugins:
                raise PluginNotFoundError(
                    f"Plugin '{name}' not found",
                    plugin_name=name
                )

            self._enabled.add(name)
            self._disabled.discard(name)
            self._plugins[name].metadata.enabled = True

    def disable(self, name: str) -> None:
        """Disable a plugin.

        Args:
            name: Plugin name to disable.

        Raises:
            PluginNotFoundError: If plugin not found.
        """
        with self._lock:
            if name not in self._plugins:
                raise PluginNotFoundError(
                    f"Plugin '{name}' not found",
                    plugin_name=name
                )

            self._disabled.add(name)
            self._enabled.discard(name)
            self._plugins[name].metadata.enabled = False

    def is_registered(self, name: str) -> bool:
        """Check if a plugin is registered.

        Args:
            name: Plugin name.

        Returns:
            True if registered, False otherwise.
        """
        return name in self._plugins

    def is_enabled(self, name: str) -> bool:
        """Check if a plugin is enabled.

        Args:
            name: Plugin name.

        Returns:
            True if enabled, False otherwise.
        """
        return name in self._enabled

    def count(self) -> int:
        """Get total number of registered plugins.

        Returns:
            Number of registered plugins.
        """
        return len(self._plugins)

    def clear(self) -> None:
        """Clear all registered plugins."""
        with self._lock:
            self._plugins.clear()
            self._metadata.clear()
            self._enabled.clear()
            self._disabled.clear()
