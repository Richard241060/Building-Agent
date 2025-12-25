"""
Tool Helpers - Singleton Pattern for FeatureToolLoader

Provides thread-safe singleton access to FeatureToolLoader instance
to prevent duplicate instantiation and 3-4x tool loading.

Thread-Safety: Double-Checked Locking Pattern
"""

import threading
from pathlib import Path
from typing import Optional, Dict, Any
import logging

# Import exceptions from centralized module
from ba_components.exceptions import (
    ToolError,
    ToolNotFoundError,
    ToolExecutionError
)

logger = logging.getLogger(__name__)

# Singleton state
_tool_loader = None
_tool_loader_lock = threading.Lock()


def get_tool_loader(features_dir: Optional[Path] = None):
    """
    Get thread-safe singleton FeatureToolLoader instance.
    
    Uses Double-Checked Locking Pattern:
    - Fast check without lock (optimization)
    - Lock only on first call
    - Second check inside lock (safety)
    
    Args:
        features_dir: Path to features directory (only needed on first call)
                     Defaults to E:/Building_Agent/features
    
    Returns:
        FeatureToolLoader: Singleton instance
        
    Example:
        >>> loader = get_tool_loader()
        >>> tool = loader.get_tool('web_search')
    """
    global _tool_loader
    
    # First check (fast, no lock)
    if _tool_loader is None:
        # Acquire lock only on first call
        with _tool_loader_lock:
            # Second check (safe, inside lock)
            if _tool_loader is None:
                logger.info("🔧 Initializing FeatureToolLoader (singleton)")
                
                # Import here to avoid circular dependency
                from feature_integration.tool_loader import FeatureToolLoader
                
                # Default features_dir if not provided
                if features_dir is None:
                    # Assume script is running from E:/Building_Agent
                    features_dir = Path(__file__).parent.parent.parent / "features"
                
                logger.info(f"   Features dir: {features_dir}")
                _tool_loader = FeatureToolLoader(features_dir)
                
                # Load tools
                loaded_tools = _tool_loader.scan_and_load()
                logger.info(f"✅ FeatureToolLoader initialized with {len(loaded_tools)} tools")
    
    return _tool_loader


def get_tool(tool_name: str):
    """
    Get specific tool from singleton loader.
    
    Args:
        tool_name: Name of the tool to retrieve
        
    Returns:
        FeatureTool instance
        
    Raises:
        ToolNotFoundError: If tool doesn't exist
        
    Example:
        >>> web_search = get_tool('web_search')
        >>> result = web_search.execute(query="weather")
    """
    loader = get_tool_loader()
    
    if tool_name not in loader.loaded_tools:
        available = ', '.join(list(loader.loaded_tools.keys())[:5])
        raise ToolNotFoundError(
            f"Tool '{tool_name}' not found. Available: {available}..."
        )
    
    return loader.loaded_tools[tool_name]


def execute_tool(tool_name: str, **kwargs) -> Dict[str, Any]:
    """
    Execute tool by name with parameters.
    
    Args:
        tool_name: Name of the tool
        **kwargs: Tool execution parameters
        
    Returns:
        Dict with execution result
        
    Raises:
        ToolNotFoundError: If tool doesn't exist
        ToolExecutionError: If execution fails
        
    Example:
        >>> result = execute_tool('web_search', query='Python tutorial')
        >>> print(result['success'])
    """
    tool = get_tool(tool_name)
    
    try:
        result = tool.execute(**kwargs)
        logger.debug(f"✓ Tool '{tool_name}' executed successfully")
        return result
        
    except Exception as e:
        logger.error(f"✗ Tool '{tool_name}' execution failed: {e}")
        raise ToolExecutionError(f"Execution failed: {str(e)}") from e


def list_available_tools() -> list:
    """
    List all available tool names.
    
    Returns:
        List of tool names
        
    Example:
        >>> tools = list_available_tools()
        >>> print(f"Found {len(tools)} tools")
    """
    loader = get_tool_loader()
    return list(loader.loaded_tools.keys())


def reset_tool_loader():
    """
    Reset singleton (mainly for testing).
    
    WARNING: Only use in tests! Will force reload of all tools.
    """
    global _tool_loader
    
    with _tool_loader_lock:
        if _tool_loader is not None:
            logger.warning("⚠️ Resetting FeatureToolLoader singleton")
            _tool_loader = None


# Module-level docstring for import
__all__ = [
    'get_tool_loader',
    'get_tool',
    'execute_tool',
    'list_available_tools',
    'reset_tool_loader',
    'ToolError',
    'ToolNotFoundError',
    'ToolExecutionError',
]
