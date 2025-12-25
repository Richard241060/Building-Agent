"""
Unit tests for PluginRegistry - Corrected API
Tests plugin registration, retrieval, and management.
"""
import pytest
from plugin_system.plugin_registry import PluginRegistry, PluginConflictError, PluginNotFoundError
from plugin_system.plugin_base import PluginBase, PluginMetadata
from typing import Dict, Any


class MockPlugin(PluginBase):
    """Mock plugin for testing."""

    def __init__(self, name: str, version: str = "1.0.0"):
        metadata = PluginMetadata(
            name=name,
            version=version,
            author="test",
            description=f"Mock plugin {name}"
        )
        super().__init__(metadata)

    def initialize(self, context: Dict[str, Any]) -> None:
        self._context = context

    def shutdown(self) -> None:
        pass

    def execute(self, *args, **kwargs) -> Any:
        return f"executed_{self.get_name()}"


@pytest.mark.unit
@pytest.mark.plugin
class TestPluginRegistry:
    """Tests for PluginRegistry."""

    def test_register_plugin(self):
        """Register plugin successfully."""
        registry = PluginRegistry()
        plugin = MockPlugin("test_plugin")

        registry.register(plugin)

        retrieved = registry.get("test_plugin")
        assert retrieved is not None
        assert retrieved.get_name() == "test_plugin"

    def test_register_duplicate_raises_error(self):
        """Registering duplicate plugin raises PluginConflictError."""
        registry = PluginRegistry()
        plugin1 = MockPlugin("duplicate")
        plugin2 = MockPlugin("duplicate")

        registry.register(plugin1)

        with pytest.raises(PluginConflictError):
            registry.register(plugin2)

    def test_unregister_plugin(self):
        """Unregister plugin successfully."""
        registry = PluginRegistry()
        plugin = MockPlugin("test_plugin")

        registry.register(plugin)
        assert registry.get("test_plugin") is not None

        registry.unregister("test_plugin")
        assert registry.get("test_plugin") is None

    def test_unregister_nonexistent_raises_error(self):
        """Unregistering nonexistent plugin raises PluginNotFoundError."""
        registry = PluginRegistry()

        with pytest.raises(PluginNotFoundError):
            registry.unregister("nonexistent")

    def test_get_plugin_by_name(self):
        """registry.get() returns plugin by name."""
        registry = PluginRegistry()
        plugin = MockPlugin("my_plugin", "2.0.0")

        registry.register(plugin)

        retrieved = registry.get("my_plugin")
        assert retrieved is not None
        assert retrieved.get_name() == "my_plugin"
        assert retrieved.get_version() == "2.0.0"

    def test_get_nonexistent_returns_none(self):
        """registry.get() returns None for nonexistent plugin."""
        registry = PluginRegistry()

        result = registry.get("nonexistent")
        assert result is None

    def test_get_all_plugins(self):
        """get_all() returns all registered plugins."""
        registry = PluginRegistry()
        plugin1 = MockPlugin("plugin1")
        plugin2 = MockPlugin("plugin2")
        plugin3 = MockPlugin("plugin3")

        registry.register(plugin1)
        registry.register(plugin2)
        registry.register(plugin3)

        all_plugins = registry.get_all()
        assert len(all_plugins) == 3

        names = {p.get_name() for p in all_plugins}
        assert names == {"plugin1", "plugin2", "plugin3"}

    def test_clear_registry(self):
        """clear() removes all plugins."""
        registry = PluginRegistry()
        plugin1 = MockPlugin("plugin1")
        plugin2 = MockPlugin("plugin2")

        registry.register(plugin1)
        registry.register(plugin2)
        assert len(registry.get_all()) == 2

        registry.clear()
        assert len(registry.get_all()) == 0
        assert registry.get("plugin1") is None
        assert registry.get("plugin2") is None

    def test_registry_is_NOT_singleton(self):
        """Two PluginRegistry instances are different objects."""
        registry1 = PluginRegistry()
        registry2 = PluginRegistry()

        assert registry1 is not registry2

        # Plugins registered in one should not appear in the other
        plugin = MockPlugin("test")
        registry1.register(plugin)

        assert registry1.get("test") is not None
        assert registry2.get("test") is None

    def test_register_multiple_plugins(self):
        """Can register multiple different plugins."""
        registry = PluginRegistry()
        plugins = [MockPlugin(f"plugin{i}") for i in range(5)]

        for plugin in plugins:
            registry.register(plugin)

        assert len(registry.get_all()) == 5

        for i in range(5):
            assert registry.get(f"plugin{i}") is not None