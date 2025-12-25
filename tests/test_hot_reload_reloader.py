"""
Unit tests for HotReloadReloader
Tests plugin reloading functionality.
"""
import pytest
from pathlib import Path
from unittest.mock import Mock, patch
from plugin_system.plugin_base import PluginBase, PluginMetadata
from typing import Dict, Any


class ReloadablePlugin(PluginBase):
    """Plugin that can be reloaded."""

    version_counter = 1

    def __init__(self):
        metadata = PluginMetadata(
            name="reloadable",
            version=f"{self.version_counter}.0.0",
            author="test",
            description="Reloadable plugin"
        )
        super().__init__(metadata)

    def initialize(self, context: Dict[str, Any]) -> None:
        self._context = context

    def shutdown(self) -> None:
        pass

    def execute(self, *args, **kwargs) -> Any:
        return f"version_{self.version_counter}"


@pytest.mark.unit
@pytest.mark.hot_reload
class TestHotReloadReloader:
    """Tests for HotReloadReloader."""

    def test_reloader_initialization(self):
        """HotReloadReloader can be initialized."""
        from hot_reload.reloader import HotReloadReloader

        reloader = HotReloadReloader()
        assert reloader is not None

    @patch('plugin_system.plugin_loader.PluginLoader')
    def test_reload_plugin(self, mock_loader_class, temp_plugin_dir):
        """Reload plugin successfully."""

        mock_loader = Mock()
        mock_loader_class.return_value = mock_loader

        old_plugin = ReloadablePlugin()
        ReloadablePlugin.version_counter = 2
        new_plugin = ReloadablePlugin()

        mock_loader.load_from_file.return_value = new_plugin

        reloader = HotReloadReloader()
        plugin_file = temp_plugin_dir / "reloadable.py"

        reloaded = reloader.reload_plugin(plugin_file, old_plugin)

        assert reloaded.get_version() == "2.0.0"

    def test_reload_nonexistent_plugin(self):
        """Reloading nonexistent plugin handles error."""

        reloader = HotReloadReloader()
        plugin_file = Path("/nonexistent/plugin.py")
        old_plugin = ReloadablePlugin()

        with pytest.raises(Exception):
            reloader.reload_plugin(plugin_file, old_plugin)