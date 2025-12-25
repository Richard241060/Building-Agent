"""Plugin system core module."""

from typing import Optional

from .plugin_manager import PluginManager
from .plugin_loader import PluginLoader
from .plugin_registry import PluginRegistry
from .plugin_base import PluginBase, PluginMetadata
from .exceptions import (
    PluginError,
    PluginLoadError,
    PluginNotFoundError,
    PluginDependencyError,
)

__version__ = "1.0.0"
__all__ = [
    "PluginManager",
    "PluginLoader",
    "PluginRegistry",
    "PluginBase",
    "PluginMetadata",
    "PluginError",
    "PluginLoadError",
    "PluginNotFoundError",
    "PluginDependencyError",
]


_manager_instance: Optional[PluginManager] = None


def get_plugin_manager() -> PluginManager:
    """Get or create the global plugin manager instance.

    Returns:
        Global PluginManager instance.
    """
    global _manager_instance
    if _manager_instance is None:
        _manager_instance = PluginManager()
    return _manager_instance
