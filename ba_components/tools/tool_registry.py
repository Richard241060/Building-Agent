"""Tool Registry - Manages available tools and capabilities."""

import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any


class ToolRegistry:
    """Registry of all available tools with capabilities."""
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize registry."""
        if config_path is None:
            ba_root = Path(__file__).parent.parent.parent
            config_path = ba_root / "tool_registry.yaml"
        
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self._tools_by_id = self._index_tools()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load tool registry YAML."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Tool registry not found: {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def _index_tools(self) -> Dict[str, Dict[str, Any]]:
        """Create lookup index by tool ID."""
        index = {}
        
        for provider, tools in self.config.items():
            if provider == 'common_patterns':
                continue
            
            if isinstance(tools, list):
                for tool in tools:
                    tool_id = tool.get('id')
                    if tool_id:
                        index[tool_id] = tool
        
        return index
    
    def get_all_tools(self) -> List[Dict[str, Any]]:
        """Get all registered tools."""
        return list(self._tools_by_id.values())
    
    def get_tool(self, tool_id: str) -> Optional[Dict[str, Any]]:
        """Get tool by ID."""
        return self._tools_by_id.get(tool_id)
    
    def filter_by_capability(self, capability: str) -> List[Dict[str, Any]]:
        """Filter tools by capability."""
        matching = []
        
        for tool in self._tools_by_id.values():
            capabilities = tool.get('capabilities', [])
            if capability in capabilities:
                matching.append(tool)
        
        return matching
    
    def get_pattern_tool(self, pattern_name: str) -> Optional[str]:
        """Get preferred tool for common pattern."""
        patterns = self.config.get('common_patterns', {})
        pattern = patterns.get(pattern_name, {})
        return pattern.get('preferred_tool')
    
    def match_pattern(self, text: str) -> Optional[str]:
        """Match text against common patterns."""
        text_lower = text.lower()
        patterns = self.config.get('common_patterns', {})
        
        for pattern_name, pattern_data in patterns.items():
            pattern_list = pattern_data.get('patterns', [])
            if any(p in text_lower for p in pattern_list):
                return pattern_name
        
        return None
    
    def search_tools(self, query: str, capability: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search tools by query."""
        results = self.get_all_tools()
        
        if capability:
            results = [t for t in results if capability in t.get('capabilities', [])]
        
        query_lower = query.lower()
        scored_results = []
        
        for tool in results:
            score = 0
            name = tool.get('name', '').lower()
            caps = ' '.join(tool.get('capabilities', [])).lower()
            
            if query_lower in name:
                score += 10
            if query_lower in caps:
                score += 5
            
            if score > 0:
                scored_results.append((tool, score))
        
        scored_results.sort(key=lambda x: x[1], reverse=True)
        return [tool for tool, score in scored_results]
    
    def get_stats(self) -> Dict[str, int]:
        """Get registry statistics."""
        return {
            'total_tools': len(self._tools_by_id),
            'windows_mcp': len([t for t in self._tools_by_id.values() 
                               if t.get('metadata', {}).get('provider') == 'windows-mcp']),
            'claude': len([t for t in self._tools_by_id.values() 
                          if t.get('metadata', {}).get('provider') == 'claude']),
            'patterns': len(self.config.get('common_patterns', {}))
        }


_tool_registry_instance: Optional[ToolRegistry] = None

def get_tool_registry(config_path: Optional[str] = None) -> ToolRegistry:
    """Get tool registry singleton."""
    global _tool_registry_instance
    
    if _tool_registry_instance is None or config_path is not None:
        _tool_registry_instance = ToolRegistry(config_path)
    
    return _tool_registry_instance
