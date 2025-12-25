"""
Custom exceptions for the hot-reload system.
"""


class HotReloadError(Exception):
    """Base exception for hot-reload system errors."""
    pass


class ReloadFailedError(HotReloadError):
    """Raised when a plugin reload operation fails."""

    def __init__(self, plugin_name: str, reason: str):
        self.plugin_name = plugin_name
        self.reason = reason
        super().__init__(f"Failed to reload plugin '{plugin_name}': {reason}")


class StatePreservationError(HotReloadError):
    """Raised when plugin state cannot be preserved or restored."""

    def __init__(self, plugin_name: str, operation: str, reason: str):
        self.plugin_name = plugin_name
        self.operation = operation
        self.reason = reason
        super().__init__(
            f"State {operation} failed for plugin '{plugin_name}': {reason}"
        )


class FileWatcherError(HotReloadError):
    """Raised when file watcher encounters an error."""

    def __init__(self, directory: str, reason: str):
        self.directory = directory
        self.reason = reason
        super().__init__(
            f"File watcher error for directory '{directory}': {reason}"
        )