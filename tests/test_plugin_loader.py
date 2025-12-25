"""
Unit tests for PluginLoader
Tests dynamic plugin loading from files.
"""
import pytest
from pathlib import Path
from plugin_system.plugin_loader import PluginLoader, PluginLoadError


def create_test_plugin(directory: Path, name: str = "test_plugin") -> Path:
    """Creates a test plugin file."""
    code = f'''
from plugin_system.plugin_base import PluginBase, PluginMetadata

class Plugin(PluginBase):
    def __init__(self):
        metadata = PluginMetadata(
            name="{name}",
            version="1.0.0",
            author="test",
            description="Test plugin {name}"
        )
        super().__init__(metadata)

    def initialize(self, context):
        self._context = context

    def shutdown(self):
        pass

    def execute(self, *args, **kwargs):
        return "test_result"
'''

    plugin_file = directory / f"{name}.py"
    plugin_file.write_text(code.strip())
    return plugin_file


@pytest.mark.unit
@pytest.mark.plugin
class TestPluginLoader:
    """Tests for PluginLoader."""

    def test_load_plugin_from_file(self, temp_plugin_dir):
        """Load plugin from file successfully."""
        plugin_file = create_test_plugin(temp_plugin_dir, "valid_plugin")

        loader = PluginLoader()
        plugin = loader.load_from_file(plugin_file)

        assert plugin is not None
        assert plugin.get_name() == "valid_plugin"
        assert plugin.get_version() == "1.0.0"

    def test_load_plugin_from_directory(self, temp_plugin_dir):
        """Load all plugins from directory."""
        create_test_plugin(temp_plugin_dir, "plugin1")
        create_test_plugin(temp_plugin_dir, "plugin2")
        create_test_plugin(temp_plugin_dir, "plugin3")

        loader = PluginLoader()
        plugins = loader.load_from_directory(temp_plugin_dir)

        assert len(plugins) == 3
        names = {p.get_name() for p in plugins}
        assert names == {"plugin1", "plugin2", "plugin3"}

    def test_load_invalid_plugin_raises_error(self, temp_plugin_dir):
        """Loading invalid plugin raises PluginLoadError."""
        invalid_code = '''
# This is not a valid plugin
def some_function():
    pass
'''
        plugin_file = temp_plugin_dir / "invalid.py"
        plugin_file.write_text(invalid_code)

        loader = PluginLoader()

        with pytest.raises(PluginLoadError):
            loader.load_from_file(plugin_file)

    def test_load_plugin_with_syntax_error(self, temp_plugin_dir):
        """Loading plugin with syntax error raises PluginLoadError."""
        broken_code = '''

class Plugin(PluginBase):
    def __init__(self):
        metadata = PluginMetadata(
            name="broken",
            version="1.0.0"
            # Missing comma - syntax error
            author="test"
            description="Broken"
        )
        super().__init__(metadata)
'''
        plugin_file = temp_plugin_dir / "broken.py"
        plugin_file.write_text(broken_code)

        loader = PluginLoader()

        with pytest.raises(PluginLoadError):
            loader.load_from_file(plugin_file)

    def test_load_from_nonexistent_file(self):
        """Loading from nonexistent file raises PluginLoadError."""
        loader = PluginLoader()

        with pytest.raises(PluginLoadError):
            loader.load_from_file(Path("/nonexistent/plugin.py"))

    def test_load_from_empty_directory(self, temp_plugin_dir):
        """Loading from empty directory returns empty list."""
        loader = PluginLoader()
        plugins = loader.load_from_directory(temp_plugin_dir)

        assert plugins == []

    def test_reload_plugin(self, temp_plugin_dir):
        """Reloading plugin gets updated version."""
        plugin_file = create_test_plugin(temp_plugin_dir, "reloadable")

        loader = PluginLoader()
        plugin1 = loader.load_from_file(plugin_file)

        # Modify plugin file
        updated_code = '''

class Plugin(PluginBase):
    def __init__(self):
        metadata = PluginMetadata(
            name="reloadable",
            version="2.0.0",
            author="test",
            description="Updated plugin"
        )
        super().__init__(metadata)

    def initialize(self, context):
        pass

    def shutdown(self):
        pass

    def execute(self, *args, **kwargs):
        return "updated_result"
'''
        plugin_file.write_text(updated_code.strip())

        plugin2 = loader.load_from_file(plugin_file)

        assert plugin2.get_version() == "2.0.0"
        assert plugin2.execute() == "updated_result"