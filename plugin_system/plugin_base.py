"""Base classes for plugins."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field


@dataclass
class PluginMetadata:
    """Metadata for a plugin."""

    name: str
    version: str
    author: str
    description: str
    dependencies: List[str] = field(default_factory=list)
    enabled: bool = True
    priority: int = 0
    tags: List[str] = field(default_factory=list)
    min_system_version: Optional[str] = None
    max_system_version: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert metadata to dictionary.

        Returns:
            Dictionary representation of metadata.
        """
        return {
            "name": self.name,
            "version": self.version,
            "author": self.author,
            "description": self.description,
            "dependencies": self.dependencies,
            "enabled": self.enabled,
            "priority": self.priority,
            "tags": self.tags,
            "min_system_version": self.min_system_version,
            "max_system_version": self.max_system_version,
        }


class PluginBase(ABC):
    """Base class for all plugins."""

    def __init__(self, metadata: PluginMetadata):
        """Initialize plugin with metadata.

        Args:
            metadata: Plugin metadata.
        """
        self.metadata = metadata
        self._initialized = False
        self._context: Optional[Dict[str, Any]] = None

    @abstractmethod
    def initialize(self, context: Dict[str, Any]) -> None:
        """Initialize the plugin.

        Args:
            context: Initialization context.
        """
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """Shutdown the plugin and cleanup resources."""
        pass

    @abstractmethod
    def execute(self, *args, **kwargs) -> Any:
        """Execute the plugin's main functionality.

        Args:
            *args: Positional arguments.
            **kwargs: Keyword arguments.

        Returns:
            Plugin execution result.
        """
        pass

    def get_name(self) -> str:
        """Get plugin name.

        Returns:
            Plugin name.
        """
        return self.metadata.name

    def get_version(self) -> str:
        """Get plugin version.

        Returns:
            Plugin version.
        """
        return self.metadata.version

    def is_initialized(self) -> bool:
        """Check if plugin is initialized.

        Returns:
            True if initialized, False otherwise.
        """
        return self._initialized

    def set_context(self, context: Dict[str, Any]) -> None:
        """Set plugin execution context.

        Args:
            context: Execution context.
        """
        self._context = context

    def get_context(self) -> Optional[Dict[str, Any]]:
        """Get plugin execution context.

        Returns:
            Execution context or None.
        """
        return self._context
