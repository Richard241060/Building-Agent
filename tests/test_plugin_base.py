"""
Unit tests for PluginBase - Corrected API
Tests the abstract base class for all plugins.
"""
import pytest
from typing import Dict, Any
from plugin_system.plugin_base import PluginBase, PluginMetadata


@pytest.mark.unit
@pytest.mark.core
class TestPluginBase:
    """Tests for PluginBase abstract class."""

    def test_plugin_base_is_abstract(self):
        """PluginBase cannot be instantiated directly."""
        metadata = PluginMetadata(
            name="test",
            version="1.0.0",
            author="test",
            description="test"
        )

        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            PluginBase(metadata)

    def test_plugin_base_requires_metadata(self):
        """PluginBase.__init__ requires PluginMetadata parameter."""

        class TestPlugin(PluginBase):
            def initialize(self, context: Dict[str, Any]) -> None:
                pass

            def shutdown(self) -> None:
                pass

            def execute(self, *args, **kwargs) -> Any:
                return "test"

        # Should fail without metadata
        with pytest.raises(TypeError):
            TestPlugin()

    def test_plugin_metadata_creation(self):
        """PluginMetadata can be created with required fields."""
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            author="test_author",
            description="Test plugin description"
        )

        assert metadata.name == "test_plugin"
        assert metadata.version == "1.0.0"
        assert metadata.author == "test_author"
        assert metadata.description == "Test plugin description"
        assert metadata.enabled is True  # Default value
        assert metadata.priority == 0  # Default value

    def test_plugin_metadata_optional_fields(self):
        """PluginMetadata optional fields work correctly."""
        metadata = PluginMetadata(
            name="test",
            version="1.0.0",
            author="author",
            description="desc",
            dependencies=["dep1", "dep2"],
            enabled=False,
            priority=10,
            tags=["tag1", "tag2"]
        )

        assert metadata.dependencies == ["dep1", "dep2"]
        assert metadata.enabled is False
        assert metadata.priority == 10
        assert metadata.tags == ["tag1", "tag2"]

    def test_plugin_get_name(self):
        """get_name() returns metadata.name."""

        class TestPlugin(PluginBase):
            def initialize(self, context: Dict[str, Any]) -> None:
                pass

            def shutdown(self) -> None:
                pass

            def execute(self, *args, **kwargs) -> Any:
                return "test"

        metadata = PluginMetadata(
            name="my_plugin",
            version="1.0.0",
            author="author",
            description="desc"
        )
        plugin = TestPlugin(metadata)

        assert plugin.get_name() == "my_plugin"

    def test_plugin_get_version(self):
        """get_version() returns metadata.version."""

        class TestPlugin(PluginBase):
            def initialize(self, context: Dict[str, Any]) -> None:
                pass

            def shutdown(self) -> None:
                pass

            def execute(self, *args, **kwargs) -> Any:
                return "test"

        metadata = PluginMetadata(
            name="plugin",
            version="2.3.4",
            author="author",
            description="desc"
        )
        plugin = TestPlugin(metadata)

        assert plugin.get_version() == "2.3.4"

    def test_plugin_initialize_abstract(self):
        """initialize() must be implemented by subclasses."""

        class IncompletePlugin(PluginBase):
            def shutdown(self) -> None:
                pass

            def execute(self, *args, **kwargs) -> Any:
                return "test"

        metadata = PluginMetadata(
            name="incomplete",
            version="1.0.0",
            author="author",
            description="desc"
        )

        with pytest.raises(TypeError):
            IncompletePlugin(metadata)

    def test_plugin_shutdown_abstract(self):
        """shutdown() must be implemented by subclasses."""

        class IncompletePlugin(PluginBase):
            def initialize(self, context: Dict[str, Any]) -> None:
                pass

            def execute(self, *args, **kwargs) -> Any:
                return "test"

        metadata = PluginMetadata(
            name="incomplete",
            version="1.0.0",
            author="author",
            description="desc"
        )

        with pytest.raises(TypeError):
            IncompletePlugin(metadata)

    def test_plugin_execute_abstract(self):
        """execute() must be implemented by subclasses."""

        class IncompletePlugin(PluginBase):
            def initialize(self, context: Dict[str, Any]) -> None:
                pass

            def shutdown(self) -> None:
                pass

        metadata = PluginMetadata(
            name="incomplete",
            version="1.0.0",
            author="author",
            description="desc"
        )

        with pytest.raises(TypeError):
            IncompletePlugin(metadata)

    def test_complete_plugin_implementation(self):
        """A complete plugin implementation works correctly."""

        class CompletePlugin(PluginBase):
            def initialize(self, context: Dict[str, Any]) -> None:
                self._initialized = True
                self._context = context

            def shutdown(self) -> None:
                self._initialized = False

            def execute(self, *args, **kwargs) -> Any:
                return "executed"

        metadata = PluginMetadata(
            name="complete",
            version="1.0.0",
            author="author",
            description="Complete test plugin"
        )

        plugin = CompletePlugin(metadata)
        assert plugin.get_name() == "complete"
        assert plugin.get_version() == "1.0.0"

        context = {"key": "value"}
        plugin.initialize(context)
        assert plugin._initialized is True

        result = plugin.execute()
        assert result == "executed"

        plugin.shutdown()
        assert plugin._initialized is False