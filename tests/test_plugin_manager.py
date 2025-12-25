"""
Unit tests for PluginManager
Tests high-level plugin management functionality.
"""
import pytest
from unittest.mock import Mock, patch
from plugin_system.plugin_manager import PluginManager
from plugin_system.plugin_base import PluginBase, PluginMetadata
from typing import Dict, Any


class TestPlugin(PluginBase):
    """Test plugin implementation."""

    def __init__(self, name: str = "test_plugin"):
        metadata = PluginMetadata(
            name=name,
            version="1.0.0",
            author="test",
            description=f"Test plugin {name}"
        )
        super().__init__(metadata)
        self.initialized = False
        self.shutdown_called = False

    def initialize(self, context: Dict[str, Any]) -> None:
        self.initialized = True
        self._context = context

    def shutdown(self) -> None:
        self.shutdown_called = True
        self.initialized = False

    def execute(self, *args, **kwargs) -> Any:
        return "test_executed"


@pytest.mark.unit
@pytest.mark.plugin
class TestPluginManager:
    """Tests for PluginManager."""

    def test_initialize_plugin_manager(self):
        """PluginManager can be initialized."""
        manager = PluginManager()
        assert manager is not None

    def test_register_plugin_via_manager(self):
        """Register plugin through manager."""
        manager = PluginManager()
        plugin = TestPlugin("test1")

        manager.register_plugin(plugin)

        retrieved = manager.get_plugin("test1")
        assert retrieved is not None
        assert retrieved.get_name() == "test1"

    def test_unregister_plugin_via_manager(self):
        """Unregister plugin through manager."""
        manager = PluginManager()
        plugin = TestPlugin("test2")

        manager.register_plugin(plugin)
        assert manager.get_plugin("test2") is not None

        manager.unregister_plugin("test2")
        assert manager.get_plugin("test2") is None

    def test_initialize_all_plugins(self, mock_context):
        """Initialize all registered plugins."""
        manager = PluginManager()
        plugin1 = TestPlugin("plugin1")
        plugin2 = TestPlugin("plugin2")

        manager.register_plugin(plugin1)
        manager.register_plugin(plugin2)

        manager.initialize_all(mock_context)

        assert plugin1.initialized is True
        assert plugin2.initialized is True

    def test_shutdown_all_plugins(self, mock_context):
        """Shutdown all registered plugins."""
        manager = PluginManager()
        plugin1 = TestPlugin("plugin1")
        plugin2 = TestPlugin("plugin2")

        manager.register_plugin(plugin1)
        manager.register_plugin(plugin2)

        manager.initialize_all(mock_context)
        manager.shutdown_all()

        assert plugin1.shutdown_called is True
        assert plugin2.shutdown_called is True

    def test_execute_plugin(self, mock_context):
        """Execute specific plugin."""
        manager = PluginManager()
        plugin = TestPlugin("executable")

        manager.register_plugin(plugin)
        manager.initialize_all(mock_context)

        result = manager.execute_plugin("executable", arg1="value1")
        assert result == "test_executed"

    def test_list_all_plugins(self):
        """List all registered plugins."""
        manager = PluginManager()
        plugin1 = TestPlugin("plugin1")
        plugin2 = TestPlugin("plugin2")
        plugin3 = TestPlugin("plugin3")

        manager.register_plugin(plugin1)
        manager.register_plugin(plugin2)
        manager.register_plugin(plugin3)

        all_plugins = manager.list_plugins()
        assert len(all_plugins) == 3

        names = {p.get_name() for p in all_plugins}
        assert names == {"plugin1", "plugin2", "plugin3"}

    @patch('plugin_system.plugin_loader.PluginLoader')
    def test_load_plugins_from_directory(self, mock_loader_class, temp_plugin_dir):
        """Load plugins from directory via manager."""
        mock_loader = Mock()
        mock_loader_class.return_value = mock_loader

        plugin1 = TestPlugin("loaded1")
        plugin2 = TestPlugin("loaded2")
        mock_loader.load_from_directory.return_value = [plugin1, plugin2]

        manager = PluginManager()
        loaded = manager.load_from_directory(temp_plugin_dir)

        assert len(loaded) == 2
        assert manager.get_plugin("loaded1") is not None
        assert manager.get_plugin("loaded2") is not None

    def test_get_plugin_info(self):
        """Get plugin information."""
        manager = PluginManager()
        plugin = TestPlugin("info_plugin")

        manager.register_plugin(plugin)

        info = manager.get_plugin_info("info_plugin")
        assert info["name"] == "info_plugin"
        assert info["version"] == "1.0.0"
        assert info["author"] == "test"