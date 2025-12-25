"""
Integration tests for tool system
Tests tool registration and execution.
"""
import pytest


@pytest.mark.integration
@pytest.mark.tool
class TestToolIntegration:
    """Tests for tool integration."""

    def test_register_tool(self):
        """Register tool successfully."""
        from tools.registry import ToolRegistry
        from tools.base import Tool

        class TestTool(Tool):
            def execute(self, *args, **kwargs):
                return "tool_result"

        registry = ToolRegistry()
        tool = TestTool(name="test_tool", description="Test tool")

        registry.register(tool)
        assert registry.get("test_tool") is not None

    def test_execute_tool(self):
        """Execute registered tool."""

        class CalculatorTool(Tool):
            def execute(self, a: int, b: int, operation: str = "add"):
                if operation == "add":
                    return a + b
                elif operation == "multiply":
                    return a * b
                return 0

        registry = ToolRegistry()
        tool = CalculatorTool(name="calculator", description="Calculator")
        registry.register(tool)

        result = registry.execute("calculator", 5, 3, operation="add")
        assert result == 8

    def test_list_available_tools(self):
        """List all available tools."""

        class Tool1(Tool):
            def execute(self, *args, **kwargs):
                return "result1"

        class Tool2(Tool):
            def execute(self, *args, **kwargs):
                return "result2"

        registry = ToolRegistry()
        registry.register(Tool1(name="tool1", description="Tool 1"))
        registry.register(Tool2(name="tool2", description="Tool 2"))

        tools = registry.list_tools()
        assert len(tools) == 2