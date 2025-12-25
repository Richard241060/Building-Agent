"""
Output Formatters for Tool Results

Provides clean, structured formatting for different tool output types.
"""

from typing import Dict, Any, List
from datetime import datetime


class ToolOutputFormatter:
    """Formats tool outputs for better readability."""
    
    @staticmethod
    def format_directory_listing(result: Dict[str, Any]) -> str:
        """
        Format directory listing output.
        
        Args:
            result: Tool result with 'path', 'items', 'count' keys
            
        Returns:
            Formatted string with table layout
        """
        if not result.get('items'):
            return f"📁 **{result.get('path', 'Directory')}** is empty"
        
        lines = []
        lines.append(f"📁 **Directory:** `{result.get('path', 'N/A')}`")
        lines.append(f"📊 **Total items:** {result.get('count', 0)}")
        lines.append("")
        lines.append("| Type | Name | Size | Modified |")
        lines.append("|------|------|------|----------|")
        
        for item in result.get('items', []):
            item_type = "📁" if item.get('type') == 'directory' else "📄"
            name = item.get('name', 'N/A')
            size = ToolOutputFormatter._format_size(item.get('size', 0)) if item.get('type') == 'file' else '-'
            modified = item.get('modified', 'N/A')
            
            lines.append(f"| {item_type} | `{name}` | {size} | {modified} |")
        
        return "\n".join(lines)
    
    @staticmethod
    def format_file_content(result: Dict[str, Any]) -> str:
        """
        Format file content output.
        
        Args:
            result: Tool result with 'content', 'size', 'line_count' keys
            
        Returns:
            Formatted string with content preview
        """
        lines = []
        lines.append(f"📄 **File Content**")
        lines.append(f"📊 **Size:** {ToolOutputFormatter._format_size(result.get('size', 0))}")
        lines.append(f"📝 **Lines:** {result.get('line_count', 0)}")
        
        if result.get('truncated'):
            lines.append("⚠️ *Content truncated*")
        
        lines.append("")
        lines.append("```")
        lines.append(result.get('content', ''))
        lines.append("```")
        
        return "\n".join(lines)
    
    @staticmethod
    def format_file_info(result: Dict[str, Any]) -> str:
        """
        Format file info output.
        
        Args:
            result: Tool result with file metadata
            
        Returns:
            Formatted string with metadata table
        """
        lines = []
        item_type = "📁 Directory" if result.get('type') == 'directory' else "📄 File"
        lines.append(f"{item_type}: **{result.get('name', 'N/A')}**")
        lines.append("")
        lines.append("| Property | Value |")
        lines.append("|----------|-------|")
        lines.append(f"| **Path** | `{result.get('path', 'N/A')}` |")
        lines.append(f"| **Type** | {result.get('type', 'N/A')} |")
        
        if result.get('size') is not None:
            lines.append(f"| **Size** | {ToolOutputFormatter._format_size(result.get('size', 0))} |")
        
        if result.get('extension'):
            lines.append(f"| **Extension** | {result.get('extension', 'N/A')} |")
        
        lines.append(f"| **Created** | {result.get('created', 'N/A')} |")
        lines.append(f"| **Modified** | {result.get('modified', 'N/A')} |")
        
        # Permissions
        perms = result.get('permissions', {})
        perm_str = []
        if perms.get('readable'): perm_str.append("Read")
        if perms.get('writable'): perm_str.append("Write")
        if perms.get('executable'): perm_str.append("Execute")
        lines.append(f"| **Permissions** | {', '.join(perm_str) if perm_str else 'None'} |")
        
        if result.get('size_warning'):
            lines.append("")
            lines.append(f"⚠️ *{result.get('size_warning')}*")
        
        return "\n".join(lines)
    
    @staticmethod
    def format_search_results(result: Dict[str, Any]) -> str:
        """
        Format file search results.
        
        Args:
            result: Tool result with 'matches', 'count', 'pattern' keys
            
        Returns:
            Formatted string with search results
        """
        lines = []
        lines.append(f"🔍 **Search Results**")
        lines.append(f"📁 **Directory:** `{result.get('directory', 'N/A')}`")
        lines.append(f"🎯 **Pattern:** `{result.get('pattern', 'N/A')}`")
        lines.append(f"🔄 **Recursive:** {'Yes' if result.get('recursive') else 'No'}")
        lines.append(f"📊 **Matches found:** {result.get('count', 0)}")
        lines.append("")
        
        matches = result.get('matches', [])
        if not matches:
            lines.append("*No files found matching the pattern*")
        else:
            # Group by directory for better readability
            if len(matches) <= 20:
                lines.append("**Found files:**")
                for match in matches:
                    lines.append(f"- `{match}`")
            else:
                lines.append("**First 20 matches:**")
                for match in matches[:20]:
                    lines.append(f"- `{match}`")
                lines.append("")
                lines.append(f"*...and {len(matches) - 20} more files*")
        
        return "\n".join(lines)
    
    @staticmethod
    def format_calculation(result: Any) -> str:
        """
        Format calculation result.
        
        Args:
            result: Calculation result (number or dict)
            
        Returns:
            Formatted string
        """
        if isinstance(result, dict):
            if 'result' in result:
                return f"🧮 **Result:** `{result['result']}`"
            return f"🧮 **Result:** `{result}`"
        return f"🧮 **Result:** `{result}`"
    
    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """
        Format file size in human-readable format.
        
        Args:
            size_bytes: Size in bytes
            
        Returns:
            Formatted size string (e.g., "1.5 MB")
        """
        if size_bytes == 0:
            return "0 B"
        
        units = ['B', 'KB', 'MB', 'GB', 'TB']
        size = float(size_bytes)
        unit_index = 0
        
        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1
        
        return f"{size:.1f} {units[unit_index]}"
    
    @staticmethod
    def auto_format(tool_name: str, result: Any) -> str:
        """
        Automatically format result based on tool name.
        
        Args:
            tool_name: Name of the tool that produced the result
            result: The tool result to format
            
        Returns:
            Formatted string
        """
        if not isinstance(result, dict):
            return str(result)
        
        # Map tool names to formatters
        formatter_map = {
            'list_directory': ToolOutputFormatter.format_directory_listing,
            'read_file': ToolOutputFormatter.format_file_content,
            'get_file_info': ToolOutputFormatter.format_file_info,
            'search_files': ToolOutputFormatter.format_search_results,
            'calculate': ToolOutputFormatter.format_calculation,
        }
        
        formatter = formatter_map.get(tool_name)
        if formatter:
            try:
                return formatter(result)
            except Exception as e:
                # Fallback to JSON if formatting fails
                return f"**Tool Result ({tool_name}):**\n```json\n{result}\n```"
        
        # Default: pretty print JSON
        import json
        return f"**Tool Result ({tool_name}):**\n```json\n{json.dumps(result, indent=2)}\n```"
