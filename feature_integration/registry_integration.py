"""
Registry Integration Module

Provides functions to integrate feature tools with the existing tool registry.
"""

import logging
from pathlib import Path
from typing import Dict

from .tool_loader import FeatureToolLoader
from .feature_tool import FeatureTool

logger = logging.getLogger(__name__)


def register_feature_tools(registry, features_dir: Path) -> Dict[str, FeatureTool]:
    """
    Scans features directory and registers all tool-type features.

    Args:
        registry: Existing ToolRegistry instance
        features_dir: Path to features directory

    Returns:
        Dictionary of registered tools

    Raises:
        Exception: If critical errors occur during registration
    """
    logger.info(f"Starting feature tool registration from: {features_dir}")

    # Create loader
    loader = FeatureToolLoader(features_dir)

    # Load all tools
    tools = loader.scan_and_load()

    # Register each tool
    registered_count = 0
    failed_count = 0

    for tool_name, tool in tools.items():
        try:
            # Register tool with registry
            registry.register_tool(tool_name, tool)
            registered_count += 1
            logger.info(f"✓ Registered feature tool: {tool_name}")
        except Exception as e:
            failed_count += 1
            logger.error(f"✗ Failed to register tool {tool_name}: {e}")

    logger.info(
        f"Feature tool registration complete: {registered_count} registered, {failed_count} failed"
    )

    return tools


class ToolRegistry:
    """
    Simple tool registry for managing feature tools.

    This is a minimal implementation. In a real system, you might want
    to use a more sophisticated registry with features like:
    - Tool versioning
    - Tool categories
    - Permission management
    - Tool dependencies
    """

    def __init__(self):
        """Initialize the tool registry."""
        self._tools: Dict[str, FeatureTool] = {}
        logger.info("ToolRegistry initialized")

    def register_tool(self, tool_name: str, tool: FeatureTool) -> None:
        """
        Register a tool.

        Args:
            tool_name: Name of the tool
            tool: FeatureTool instance

        Raises:
            ValueError: If tool name already exists
        """
        if tool_name in self._tools:
            logger.warning(f"Tool {tool_name} already registered, overwriting")

        self._tools[tool_name] = tool
        logger.debug(f"Registered tool: {tool_name}")

    def unregister_tool(self, tool_name: str) -> bool:
        """
        Unregister a tool.

        Args:
            tool_name: Name of the tool to unregister

        Returns:
            True if tool was unregistered, False if not found
        """
        if tool_name in self._tools:
            del self._tools[tool_name]
            logger.debug(f"Unregistered tool: {tool_name}")
            return True
        return False

    def get_tool(self, tool_name: str) -> FeatureTool:
        """
        Get a tool by name.

        Args:
            tool_name: Name of the tool

        Returns:
            FeatureTool instance

        Raises:
            KeyError: If tool not found
        """
        if tool_name not in self._tools:
            raise KeyError(f"Tool not found: {tool_name}")
        return self._tools[tool_name]

    def execute_tool(self, tool_name: str, **kwargs) -> Dict:
        """
        Execute a tool by name.

        Args:
            tool_name: Name of the tool to execute
            **kwargs: Parameters to pass to the tool

        Returns:
            Tool execution result

        Raises:
            KeyError: If tool not found
        """
        tool = self.get_tool(tool_name)
        return tool.execute(**kwargs)

    def get_all_tools(self) -> Dict[str, FeatureTool]:
        """
        Get all registered tools.

        Returns:
            Dictionary of tool_name -> FeatureTool
        """
        return self._tools.copy()

    def get_tool_names(self) -> list:
        """
        Get list of all tool names.

        Returns:
            List of tool names
        """
        return list(self._tools.keys())

    def get_all_tool_schemas(self) -> list:
        """
        Get schemas for all registered tools.

        Returns:
            List of tool schema dictionaries
        """
        return [tool.get_schema() for tool in self._tools.values()]

    def get_tool_schema(self, tool_name: str) -> Dict:
        """
        Get schema for a specific tool.

        Args:
            tool_name: Name of the tool

        Returns:
            Tool schema dictionary

        Raises:
            KeyError: If tool not found
        """
        tool = self.get_tool(tool_name)
        return tool.get_schema()

    def clear(self) -> None:
        """Clear all registered tools."""
        self._tools.clear()
        logger.info("Cleared all tools from registry")

    def __len__(self) -> int:
        """Return number of registered tools."""
        return len(self._tools)

    def __contains__(self, tool_name: str) -> bool:
        """Check if tool is registered."""
        return tool_name in self._tools

    def __repr__(self) -> str:
        """String representation."""
        return f"ToolRegistry(tools={len(self._tools)})"