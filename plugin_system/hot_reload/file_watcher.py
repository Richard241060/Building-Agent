"""
File system watcher for plugin hot-reload.

Monitors plugin directory for file changes and triggers reload operations.
"""

import logging
from pathlib import Path
from threading import Timer, Lock
from typing import Callable, Dict, Optional

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent

from .exceptions import FileWatcherError


logger = logging.getLogger(__name__)


class PluginFileWatcher(FileSystemEventHandler):
    """
    Watches plugin directory for file changes and triggers reloads.

    Features:
    - Debouncing to prevent multiple reloads for rapid changes
    - Filters out non-plugin files (__pycache__, .pyc, etc.)
    - Thread-safe operation
    - Automatic plugin name extraction
    """

    def __init__(
        self,
        plugin_dir: Path,
        reload_callback: Callable[[str, Path], None],
        debounce_delay: float = 0.5
    ):
        """
        Initialize the file watcher.

        Args:
            plugin_dir: Directory containing plugin files
            reload_callback: Function to call when reload is needed
                           (plugin_name: str, file_path: Path) -> None
            debounce_delay: Delay in seconds before triggering reload
        """
        super().__init__()
        self.plugin_dir = Path(plugin_dir)
        self.reload_callback = reload_callback
        self.debounce_delay = debounce_delay

        self.pending_reloads: Dict[str, Timer] = {}
        self.lock = Lock()

        # File patterns to ignore
        self.ignore_patterns = [
            '__pycache__',
            '.pyc',
            '.pyo',
            '.pyd',
            '.so',
            '.dll',
            '~',
            '.tmp',
            '.swp',
            '.DS_Store'
        ]

        logger.info(
            f"File watcher initialized for directory: {self.plugin_dir}"
        )

    def on_modified(self, event: FileSystemEvent) -> None:
        """
        Handle file modification events.

        Args:
            event: File system event
        """
        if event.is_directory:
            return

        file_path = Path(event.src_path)

        # Filter out non-Python files and ignored patterns
        if not self._should_watch_file(file_path):
            return

        logger.debug(f"Detected change in: {file_path}")

        # Extract plugin name and schedule reload
        plugin_name = self._extract_plugin_name(file_path)
        if plugin_name:
            self._schedule_reload(plugin_name, file_path)

    def on_created(self, event: FileSystemEvent) -> None:
        """
        Handle file creation events.

        Args:
            event: File system event
        """
        # Treat creation as modification for plugin files
        self.on_modified(event)

    def _should_watch_file(self, file_path: Path) -> bool:
        """
        Check if file should be watched for changes.

        Args:
            file_path: Path to file

        Returns:
            True if file should be watched, False otherwise
        """
        # Must be a Python file
        if file_path.suffix != '.py':
            return False

        # Check against ignore patterns
        file_str = str(file_path)
        for pattern in self.ignore_patterns:
            if pattern in file_str:
                return False

        return True

    def _extract_plugin_name(self, file_path: Path) -> Optional[str]:
        """
        Extract plugin name from file path.

        Args:
            file_path: Path to plugin file

        Returns:
            Plugin name or None if cannot be extracted
        """
        try:
            # Get relative path from plugin directory
            rel_path = file_path.relative_to(self.plugin_dir)

            # Convert path to module name
            # e.g., plugins/example_plugin.py -> example_plugin
            # e.g., plugins/subdir/my_plugin.py -> subdir.my_plugin
            parts = list(rel_path.parts[:-1]) + [rel_path.stem]
            plugin_name = '.'.join(parts)

            return plugin_name

        except (ValueError, AttributeError) as e:
            logger.warning(
                f"Failed to extract plugin name from {file_path}: {e}"
            )
            return None

    def _schedule_reload(self, plugin_name: str, file_path: Path) -> None:
        """
        Schedule a plugin reload with debouncing.

        Args:
            plugin_name: Name of plugin to reload
            file_path: Path to plugin file
        """
        with self.lock:
            # Cancel existing timer for this plugin
            if plugin_name in self.pending_reloads:
                self.pending_reloads[plugin_name].cancel()
                logger.debug(
                    f"Cancelled previous reload timer for: {plugin_name}"
                )

            # Create new timer
            timer = Timer(
                self.debounce_delay,
                self._trigger_reload,
                args=[plugin_name, file_path]
            )
            self.pending_reloads[plugin_name] = timer
            timer.start()

            logger.debug(
                f"Scheduled reload for plugin '{plugin_name}' "
                f"in {self.debounce_delay}s"
            )

    def _trigger_reload(self, plugin_name: str, file_path: Path) -> None:
        """
        Trigger the actual reload callback.

        Args:
            plugin_name: Name of plugin to reload
            file_path: Path to plugin file
        """
        with self.lock:
            # Remove from pending reloads
            if plugin_name in self.pending_reloads:
                del self.pending_reloads[plugin_name]

        logger.info(f"Triggering reload for plugin: {plugin_name}")

        try:
            self.reload_callback(plugin_name, file_path)
        except Exception as e:
            logger.error(
                f"Reload callback failed for plugin '{plugin_name}': {e}",
                exc_info=True
            )

    def cancel_pending_reloads(self) -> None:
        """Cancel all pending reload timers."""
        with self.lock:
            for timer in self.pending_reloads.values():
                timer.cancel()
            self.pending_reloads.clear()
        logger.info("Cancelled all pending reloads")


class FileWatcherManager:
    """
    Manages the file watcher and observer lifecycle.
    """

    def __init__(
        self,
        plugin_dir: Path,
        reload_callback: Callable[[str, Path], None],
        debounce_delay: float = 0.5
    ):
        """
        Initialize the file watcher manager.

        Args:
            plugin_dir: Directory containing plugin files
            reload_callback: Function to call when reload is needed
            debounce_delay: Delay in seconds before triggering reload
        """
        self.plugin_dir = Path(plugin_dir)
        self.reload_callback = reload_callback
        self.debounce_delay = debounce_delay

        self.watcher: Optional[PluginFileWatcher] = None
        self.observer: Optional[Observer] = None
        self.is_running = False

    def start(self) -> None:
        """
        Start watching for file changes.

        Raises:
            FileWatcherError: If watcher cannot be started
        """
        if self.is_running:
            logger.warning("File watcher is already running")
            return

        try:
            # Create watcher and observer
            self.watcher = PluginFileWatcher(
                self.plugin_dir,
                self.reload_callback,
                self.debounce_delay
            )

            self.observer = Observer()
            self.observer.schedule(
                self.watcher,
                str(self.plugin_dir),
                recursive=True
            )

            # Start observer
            self.observer.start()
            self.is_running = True

            logger.info(
                f"File watcher started for directory: {self.plugin_dir}"
            )

        except Exception as e:
            raise FileWatcherError(str(self.plugin_dir), str(e))

    def stop(self) -> None:
        """Stop watching for file changes."""
        if not self.is_running:
            logger.warning("File watcher is not running")
            return

        try:
            # Cancel pending reloads
            if self.watcher:
                self.watcher.cancel_pending_reloads()

            # Stop observer
            if self.observer:
                self.observer.stop()
                self.observer.join(timeout=5.0)

            self.is_running = False
            logger.info("File watcher stopped")

        except Exception as e:
            logger.error(f"Error stopping file watcher: {e}", exc_info=True)

    def is_alive(self) -> bool:
        """
        Check if file watcher is alive.

        Returns:
            True if watcher is running, False otherwise
        """
        return self.is_running and (
            self.observer is not None and self.observer.is_alive()
        )