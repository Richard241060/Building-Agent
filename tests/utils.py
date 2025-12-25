"""
Utility functions and helpers for tests.
"""
from typing import Any, Dict, Optional
from pathlib import Path
from unittest.mock import Mock


def create_mock_plugin(
    name: str = "mock_plugin",
    version: str = "1.0.0",
    author: str = "test",
    description: str = "Mock plugin"
) -> Any:
    """
    Creates a mock plugin instance for testing.

    Args:
        name: Plugin name
        version: Plugin version
        author: Plugin author
        description: Plugin description

    Returns:
        Mock plugin instance
    """
    from plugin_system.plugin_base import PluginBase, PluginMetadata

    class MockPlugin(PluginBase):
        def __init__(self):
            metadata = PluginMetadata(
                name=name,
                version=version,
                author=author,
                description=description
            )
            super().__init__(metadata)
            self.initialized = False
            self.execute_count = 0

        def initialize(self, context: Dict[str, Any]) -> None:
            self.initialized = True
            self._context = context

        def shutdown(self) -> None:
            self.initialized = False

        def execute(self, *args, **kwargs) -> Any:
            self.execute_count += 1
            return f"executed_{self.execute_count}"

    return MockPlugin()


def create_test_plugin_file(
    directory: Path,
    plugin_name: str = "test_plugin",
    class_name: str = "Plugin"
) -> Path:
    """
    Creates a test plugin file in the specified directory.

    Args:
        directory: Directory to create plugin in
        plugin_name: Name of the plugin
        class_name: Name of the plugin class

    Returns:
        Path to created plugin file
    """
    plugin_code = f'''

class {class_name}(PluginBase):
    def __init__(self):
        metadata = PluginMetadata(
            name="{plugin_name}",
            version="1.0.0",
            author="test",
            description="Test plugin {plugin_name}"
        )
        super().__init__(metadata)

    def initialize(self, context):
        self._context = context

    def shutdown(self):
        pass

    def execute(self, *args, **kwargs):
        return "test_result"
'''

    plugin_file = directory / f"{plugin_name}.py"
    plugin_file.write_text(plugin_code.strip())
    return plugin_file


def assert_plugin_valid(plugin: Any) -> None:
    """
    Asserts that a plugin instance is valid.

    Args:
        plugin: Plugin instance to validate

    Raises:
        AssertionError: If plugin is invalid
    """
    assert hasattr(plugin, 'metadata'), "Plugin must have metadata attribute"
    assert hasattr(plugin, 'initialize'), "Plugin must have initialize method"
    assert hasattr(plugin, 'shutdown'), "Plugin must have shutdown method"
    assert hasattr(plugin, 'execute'), "Plugin must have execute method"
    assert hasattr(plugin, 'get_name'), "Plugin must have get_name method"
    assert hasattr(plugin, 'get_version'), "Plugin must have get_version method"


def create_mock_context(
    config: Optional[Dict[str, Any]] = None,
    logger: Optional[Any] = None
) -> Dict[str, Any]:
    """
    Creates a mock context for plugin initialization.

    Args:
        config: Optional configuration dictionary
        logger: Optional logger instance

    Returns:
        Mock context dictionary
    """
    return {
        "config": config or {"debug": False},
        "logger": logger or Mock(),
        "event_bus": Mock(),
        "data_path": "/tmp/test"
    }