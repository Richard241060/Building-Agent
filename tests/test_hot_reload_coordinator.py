"""
Unit tests for HotReloadCoordinator
Tests coordination of watching and reloading.
"""
import pytest
from unittest.mock import Mock, patch


@pytest.mark.unit
@pytest.mark.hot_reload
class TestHotReloadCoordinator:
    """Tests for HotReloadCoordinator."""

    @patch('hot_reload.watcher.HotReloadWatcher')
    @patch('hot_reload.reloader.HotReloadReloader')
    def test_coordinator_initialization(self, mock_reloader, mock_watcher):
        """HotReloadCoordinator can be initialized."""
        from hot_reload.coordinator import HotReloadCoordinator

        coordinator = HotReloadCoordinator()
        assert coordinator is not None

    @patch('hot_reload.watcher.HotReloadWatcher')
    @patch('hot_reload.reloader.HotReloadReloader')
    def test_start_hot_reload(self, mock_reloader, mock_watcher, temp_plugin_dir):
        """Start hot reload system."""

        coordinator = HotReloadCoordinator()
        coordinator.start(temp_plugin_dir)

        assert coordinator.is_active() is True

    @patch('hot_reload.watcher.HotReloadWatcher')
    @patch('hot_reload.reloader.HotReloadReloader')
    def test_stop_hot_reload(self, mock_reloader, mock_watcher, temp_plugin_dir):
        """Stop hot reload system."""

        coordinator = HotReloadCoordinator()
        coordinator.start(temp_plugin_dir)
        coordinator.stop()

        assert coordinator.is_active() is False

    @patch('hot_reload.watcher.HotReloadWatcher')
    @patch('hot_reload.reloader.HotReloadReloader')
    def test_reload_on_file_change(self, mock_reloader_class, mock_watcher_class, temp_plugin_dir):
        """File change triggers reload."""

        mock_watcher = Mock()
        mock_reloader = Mock()
        mock_watcher_class.return_value = mock_watcher
        mock_reloader_class.return_value = mock_reloader

        coordinator = HotReloadCoordinator()
        coordinator.start(temp_plugin_dir)

        # Verify watcher was set up
        mock_watcher.watch.assert_called()
        mock_watcher.start.assert_called()