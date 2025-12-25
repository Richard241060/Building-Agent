"""
Reload coordinator for plugin hot-reload system.

Coordinates file watching, reload scheduling, and status updates.
"""

import logging
from pathlib import Path
from queue import Queue, Empty
from threading import Thread, Event
from typing import Callable, Optional, Tuple, Any
import time

from .file_watcher import FileWatcherManager
from .exceptions import HotReloadError


logger = logging.getLogger(__name__)


class ReloadCoordinator:
    """
    Coordinates plugin hot-reload operations.

    Features:
    - Queue-based reload scheduling
    - Prevents concurrent reloads of same plugin
    - Status callbacks for GUI integration
    - Graceful shutdown
    """

    def __init__(self, plugin_manager: Any):
        """
        Initialize the reload coordinator.

        Args:
            plugin_manager: Plugin manager instance
        """
        self.plugin_manager = plugin_manager
        self.reload_queue: Queue[Tuple[str, Path]] = Queue()
        self.is_running = False
        self.stop_event = Event()

        self.watcher_manager: Optional[FileWatcherManager] = None
        self.reload_thread: Optional[Thread] = None
        self.status_callback: Optional[Callable[[str], None]] = None

        self.active_reloads = set()
        self.reload_stats = {
            'total': 0,
            'successful': 0,
            'failed': 0
        }

    def start(
        self,
        plugin_dir: Path,
        status_callback: Optional[Callable[[str], None]] = None,
        debounce_delay: float = 0.5
    ) -> None:
        """
        Start the hot-reload coordinator.

        Args:
            plugin_dir: Directory containing plugin files
            status_callback: Callback for status updates
            debounce_delay: Delay before triggering reload

        Raises:
            HotReloadError: If coordinator cannot be started
        """
        if self.is_running:
            logger.warning("Reload coordinator is already running")
            return

        try:
            self.status_callback = status_callback
            self.stop_event.clear()

            # Start file watcher
            self.watcher_manager = FileWatcherManager(
                plugin_dir,
                self._schedule_reload,
                debounce_delay
            )
            self.watcher_manager.start()

            # Start reload worker thread
            self.reload_thread = Thread(
                target=self._process_reloads,
                name="PluginReloadWorker",
                daemon=True
            )
            self.reload_thread.start()

            self.is_running = True
            self._update_status("Hot-reload started")
            logger.info("Reload coordinator started")

        except Exception as e:
            raise HotReloadError(f"Failed to start coordinator: {e}")

    def stop(self) -> None:
        """Stop the hot-reload coordinator."""
        if not self.is_running:
            logger.warning("Reload coordinator is not running")
            return

        logger.info("Stopping reload coordinator...")

        # Signal threads to stop
        self.is_running = False
        self.stop_event.set()

        # Stop file watcher
        if self.watcher_manager:
            self.watcher_manager.stop()

        # Wait for reload thread
        if self.reload_thread and self.reload_thread.is_alive():
            self.reload_thread.join(timeout=5.0)

        self._update_status("Hot-reload stopped")
        logger.info("Reload coordinator stopped")

    def _schedule_reload(self, plugin_name: str, file_path: Path) -> None:
        """
        Schedule a plugin reload.

        Args:
            plugin_name: Name of plugin to reload
            file_path: Path to plugin file
        """
        if not self.is_running:
            return

        # Check if already scheduled or in progress
        if plugin_name in self.active_reloads:
            logger.debug(
                f"Reload already in progress for plugin: {plugin_name}"
            )
            return

        self.active_reloads.add(plugin_name)
        self.reload_queue.put((plugin_name, file_path))

        self._update_status(f"Reload scheduled: {plugin_name}")
        logger.info(f"Scheduled reload for plugin: {plugin_name}")

    def _process_reloads(self) -> None:
        """Worker thread that processes reload queue."""
        logger.info("Reload worker thread started")

        while self.is_running:
            try:
                # Get next reload request with timeout
                plugin_name, file_path = self.reload_queue.get(timeout=1.0)

                # Execute reload
                self._execute_reload(plugin_name, file_path)

                # Mark as complete
                if plugin_name in self.active_reloads:
                    self.active_reloads.remove(plugin_name)

            except Empty:
                # No items in queue, continue
                continue
            except Exception as e:
                logger.error(
                    f"Error in reload worker thread: {e}",
                    exc_info=True
                )

        logger.info("Reload worker thread stopped")

    def _execute_reload(self, plugin_name: str, file_path: Path) -> None:
        """
        Execute a plugin reload.

        Args:
            plugin_name: Name of plugin to reload
            file_path: Path to plugin file
        """
        self.reload_stats['total'] += 1

        self._update_status(f"Reloading: {plugin_name}")
        logger.info(f"Executing reload for plugin: {plugin_name}")

        start_time = time.time()

        try:
            # Call plugin manager's reload method
            success = self.plugin_manager.reload_plugin(
                plugin_name,
                file_path
            )

            elapsed = time.time() - start_time

            if success:
                self.reload_stats['successful'] += 1
                message = f"✅ Reloaded: {plugin_name} ({elapsed:.2f}s)"
                self._update_status(message)
                logger.info(message)
            else:
                self.reload_stats['failed'] += 1
                message = f"❌ Reload failed: {plugin_name}"
                self._update_status(message)
                logger.error(message)

        except Exception as e:
            self.reload_stats['failed'] += 1
            elapsed = time.time() - start_time
            message = f"❌ Reload error for {plugin_name}: {e}"
            self._update_status(message)
            logger.error(message, exc_info=True)

    def manual_reload(self, plugin_name: str) -> bool:
        """
        Manually trigger a plugin reload.

        Args:
            plugin_name: Name of plugin to reload

        Returns:
            True if reload was successful, False otherwise
        """
        if not self.is_running:
            logger.warning("Cannot reload: coordinator is not running")
            return False

        try:
            # Find plugin file path
            file_path = self._find_plugin_file(plugin_name)
            if file_path is None:
                logger.error(f"Plugin file not found: {plugin_name}")
                return False

            # Schedule reload
            self._schedule_reload(plugin_name, file_path)
            return True

        except Exception as e:
            logger.error(f"Manual reload failed: {e}", exc_info=True)
            return False

    def _find_plugin_file(self, plugin_name: str) -> Optional[Path]:
        """
        Find the file path for a plugin.

        Args:
            plugin_name: Name of the plugin

        Returns:
            Path to plugin file or None if not found
        """
        try:
            # Get plugin from manager
            plugin = self.plugin_manager.get_plugin(plugin_name)
            if plugin is None:
                return None

            # Try to get file path from plugin module
            if hasattr(plugin, '__module__'):
                module = __import__(plugin.__module__)
                if hasattr(module, '__file__'):
                    return Path(module.__file__)

            return None

        except Exception as e:
            logger.error(
                f"Error finding plugin file for '{plugin_name}': {e}"
            )
            return None

    def _update_status(self, message: str) -> None:
        """
        Send status update to callback.

        Args:
            message: Status message
        """
        if self.status_callback:
            try:
                self.status_callback(message)
            except Exception as e:
                logger.error(
                    f"Error in status callback: {e}",
                    exc_info=True
                )

    def get_stats(self) -> dict:
        """
        Get reload statistics.

        Returns:
            Dictionary containing reload stats
        """
        return {
            'is_running': self.is_running,
            'queue_size': self.reload_queue.qsize(),
            'active_reloads': len(self.active_reloads),
            **self.reload_stats
        }

    def is_alive(self) -> bool:
        """
        Check if coordinator is alive and healthy.

        Returns:
            True if coordinator is running properly, False otherwise
        """
        if not self.is_running:
            return False

        # Check if reload thread is alive
        if not self.reload_thread or not self.reload_thread.is_alive():
            return False

        # Check if file watcher is alive
        if not self.watcher_manager or not self.watcher_manager.is_alive():
            return False

        return True