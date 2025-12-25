"""
Plugin Hot-Reload System for BA1.0

Provides automatic file monitoring and plugin reloading capabilities
without requiring system restart.

NOTE: Requires 'watchdog' library. Install with: pip install watchdog
"""

# Hot-Reload ist optional - funktioniert ohne watchdog mit manual reload
try:
    from .file_watcher import PluginFileWatcher
    from .reloader import PluginReloader
    from .state_preserver import StatePreserver
    from .coordinator import ReloadCoordinator
    from .exceptions import (
        HotReloadError,
        ReloadFailedError,
        StatePreservationError,
        FileWatcherError
    )
    HOT_RELOAD_AVAILABLE = True
except ImportError as e:
    # Watchdog nicht installiert - nur manueller Reload verfügbar
    PluginFileWatcher = None
    PluginReloader = None
    StatePreserver = None
    ReloadCoordinator = None
    HotReloadError = Exception
    ReloadFailedError = Exception
    StatePreservationError = Exception
    FileWatcherError = Exception
    HOT_RELOAD_AVAILABLE = False

__version__ = "1.0.0"
__all__ = [
    "PluginFileWatcher",
    "PluginReloader",
    "StatePreserver",
    "ReloadCoordinator",
    "HotReloadError",
    "ReloadFailedError",
    "StatePreservationError",
    "FileWatcherError",
    "HOT_RELOAD_AVAILABLE"
]
