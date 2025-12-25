# 🔌 BA1.0 Plugins Directory

This directory contains all BA1.0 plugins. Each plugin extends BA's functionality.

## 📂 Structure

```
plugins/
├── core/           # Core system plugins (priority 100)
├── tools/          # Tool integration plugins (priority 50)
├── features/       # User-facing features (priority 10)
└── README.md       # This file
```

## 🚀 Quick Start

### Creating a New Plugin

1. Create a folder: `plugins/features/my_plugin/`
2. Add `__init__.py` with plugin class:

```python
from plugin_system.plugin_base import PluginBase, PluginMetadata

class MyPlugin(PluginBase):
    metadata = PluginMetadata(
        name="MyPlugin",
        version="1.0.0",
        author="Your Name",
        description="What does this plugin do?",
        dependencies=[],  # List other plugin names if needed
        enabled=True,
        priority=10
    )
    
    def __init__(self, metadata=None):
        super().__init__(metadata or self.__class__.metadata)
        # Your initialization here
    
    def initialize(self, context):
        """Called when BA starts."""
        self._initialized = True
        self._context = context
        # Access: context['ollama_client'], context['logger'], etc.
    
    def execute(self, *args, **kwargs):
        """Main plugin functionality."""
        # Your code here
        return result
    
    def shutdown(self):
        """Cleanup when BA stops."""
        self._initialized = False
```

3. Restart BA → Plugin loads automatically!

## 🔧 Available Context

When your plugin initializes, it receives a context dict with:

- **ollama_client** - Ollama API interface
- **memory_system** - ChromaDB memory access
- **logger** - Centralized logging
- **config** - BA configuration
- **tool_registry** - Tool registration system

## 📋 Plugin Categories

### Core Plugins (priority: 100)
Essential system functionality. Loaded first.
- Examples: OllamaInterface, MemorySystem, LoggingSystem

### Tool Plugins (priority: 50)
External tool integrations. Depend on core plugins.
- Examples: WindowsMCP, WebSearch, FileOperations

### Feature Plugins (priority: 10)
User-facing features. Can depend on core + tool plugins.
- Examples: RAMMonitor, ModelSwitcher, CodeReviewer

## 🎯 Best Practices

1. **Keep it simple** - One plugin = one responsibility
2. **Declare dependencies** - List required plugins in metadata
3. **Handle errors gracefully** - Don't crash BA!
4. **Log important events** - Use context['logger']
5. **Test your plugin** - Create tests/test_*.py
6. **Document your API** - Clear docstrings

## 🔍 Plugin Discovery

BA automatically scans these locations:
1. `plugins/core/*.py`
2. `plugins/tools/*.py`
3. `plugins/features/*.py`

Any Python file with a PluginBase subclass will be loaded.

## ⚠️ Important Notes

- **No circular dependencies** - Plugin A → B → A will fail
- **Priority matters** - Higher priority = loads first
- **Enabled flag** - Set to False to disable without deleting
- **Thread safety** - Use locks if modifying shared state

## 📖 More Information

See: `E:\Building_Agent\PLUGIN_DEVELOPER_GUIDE.md` (coming soon)

---

**Happy Plugin Development! 🚀**
