"""Custom exceptions for plugin system."""


class PluginError(Exception):
    """Base exception for all plugin-related errors."""

    def __init__(self, message: str, plugin_name: str = None):
        """Initialize plugin error.

        Args:
            message: Error message.
            plugin_name: Optional plugin name.
        """
        self.plugin_name = plugin_name
        super().__init__(message)


class PluginLoadError(PluginError):
    """Exception raised when a plugin fails to load."""
    pass


class PluginNotFoundError(PluginError):
    """Exception raised when a plugin is not found."""
    pass


class PluginDependencyError(PluginError):
    """Exception raised when plugin dependencies cannot be resolved."""
    pass


class PluginValidationError(PluginError):
    """Exception raised when plugin validation fails."""
    pass


class PluginConflictError(PluginError):
    """Exception raised when plugins conflict with each other."""
    pass


class PluginVersionError(PluginError):
    """Exception raised when plugin version is incompatible."""
    pass
