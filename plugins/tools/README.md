# Tool Plugins

Integration plugins for external tools and APIs.

**Priority: 50** (loaded after core, before features)

## Examples

- Windows MCP (filesystem, PowerShell, UI automation)
- Web Search (Brave API)
- Git Integration
- File Operations

## Guidelines

- Depend on core plugins only
- Handle API failures gracefully
- Provide clear error messages
- Document API requirements (keys, etc.)
