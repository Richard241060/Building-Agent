"""Tool Repository - Phase 2.2

Repository wrapping FeatureToolLoader for clean data access abstraction.
"""

import logging
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from ba_components.interfaces.repository import (
    IRepository,
    QueryOptions,
    QueryFilter,
    EntityNotFoundError
)


logger = logging.getLogger(__name__)


@dataclass
class Tool:
    """Tool entity."""
    id: str  # Tool name (e.g., 'ba_remember')
    name: str
    description: str
    feature_name: str
    category: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        # Ensure id is set
        if not self.id and self.name:
            self.id = self.name


class ToolRepository(IRepository[Tool, str]):
    """Repository for BA Tools.
    
    Wraps FeatureToolLoader to provide clean repository interface.
    """
    
    def __init__(self, tool_loader):
        """Initialize tool repository.
        
        Args:
            tool_loader: FeatureToolLoader instance
        """
        self._loader = tool_loader
        logger.info("[ToolRepository] Initialized")
    
    def get_by_id(self, id: str) -> Optional[Tool]:
        """Get tool by name/ID."""
        tool_obj = self._loader.get_tool(id)
        if not tool_obj:
            return None
        
        return self._convert_to_entity(id, tool_obj)
    
    def get_all(self, options: Optional[QueryOptions] = None) -> List[Tool]:
        """Get all tools."""
        tools = []
        
        for tool_name, tool_obj in self._loader.loaded_tools.items():
            tool = self._convert_to_entity(tool_name, tool_obj)
            tools.append(tool)
        
        # Apply filters/sorting if provided
        if options:
            tools = self._apply_options(tools, options)
        
        return tools
    
    def find(self, options: QueryOptions) -> List[Tool]:
        """Find tools matching criteria."""
        return self.get_all(options)
    
    def exists(self, id: str) -> bool:
        """Check if tool exists."""
        return self._loader.get_tool(id) is not None
    
    def count(self, options: Optional[QueryOptions] = None) -> int:
        """Count tools."""
        if not options or not options.filters:
            return len(self._loader.loaded_tools)
        
        # Count filtered
        tools = self.get_all(options)
        return len(tools)
    
    def add(self, entity: Tool) -> str:
        """Add new tool (not supported for FeatureToolLoader)."""
        raise NotImplementedError("ToolRepository is read-only")
    
    def update(self, id: str, entity: Tool) -> bool:
        """Update tool (not supported for FeatureToolLoader)."""
        raise NotImplementedError("ToolRepository is read-only")
    
    def delete(self, id: str) -> bool:
        """Delete tool (not supported for FeatureToolLoader)."""
        raise NotImplementedError("ToolRepository is read-only")
    
    def delete_all(self, options: Optional[QueryOptions] = None) -> int:
        """Delete tools (not supported for FeatureToolLoader)."""
        raise NotImplementedError("ToolRepository is read-only")
    
    # Helper methods
    
    def _convert_to_entity(self, tool_name: str, tool_obj: Any) -> Tool:
        """Convert tool object to Tool entity."""
        return Tool(
            id=tool_name,
            name=tool_name,
            description=getattr(tool_obj, 'description', ''),
            feature_name=getattr(tool_obj, 'feature_name', ''),
            category=getattr(tool_obj, 'category', None),
            parameters=getattr(tool_obj, 'parameters', None)
        )
    
    def _apply_options(self, tools: List[Tool], options: QueryOptions) -> List[Tool]:
        """Apply query options to tool list."""
        # Apply filters
        if options.filters:
            filtered = []
            for tool in tools:
                tool_dict = tool.__dict__
                if all(f.matches(tool_dict) for f in options.filters):
                    filtered.append(tool)
            tools = filtered
        
        # Apply sorting
        if options.sort_by:
            try:
                tools = sorted(
                    tools,
                    key=lambda t: getattr(t, options.sort_by, ''),
                    reverse=options.sort_desc
                )
            except Exception as e:
                logger.warning(f"[ToolRepository] Sort failed: {e}")
        
        # Apply pagination
        if options.offset > 0:
            tools = tools[options.offset:]
        if options.limit:
            tools = tools[:options.limit]
        
        return tools
    
    def get_by_category(self, category: str) -> List[Tool]:
        """Get tools by category.
        
        Args:
            category: Tool category (e.g., 'Memory', 'Filesystem')
            
        Returns:
            List of tools in that category
        """
        options = QueryOptions(
            filters=[QueryFilter('category', 'eq', category)]
        )
        return self.find(options)
    
    def get_by_feature(self, feature_name: str) -> List[Tool]:
        """Get tools by feature name.
        
        Args:
            feature_name: Feature name (e.g., 'ba_memory_tools')
            
        Returns:
            List of tools from that feature
        """
        options = QueryOptions(
            filters=[QueryFilter('feature_name', 'eq', feature_name)]
        )
        return self.find(options)
    
    def search_by_description(self, query: str) -> List[Tool]:
        """Search tools by description text.
        
        Args:
            query: Search query
            
        Returns:
            List of matching tools
        """
        options = QueryOptions(
            filters=[QueryFilter('description', 'contains', query.lower())]
        )
        return self.find(options)


# Factory function
def create_tool_repository(tool_loader) -> ToolRepository:
    """Create tool repository.
    
    Args:
        tool_loader: FeatureToolLoader instance
        
    Returns:
        ToolRepository instance
    """
    return ToolRepository(tool_loader)
