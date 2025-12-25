"""
Simple Tool Handler - Keyword-based Tool Calling
Works with any Ollama model (no native function calling needed)
"""

import re
import logging
from typing import Dict, List, Any, Generator

logger = logging.getLogger(__name__)


class SimpleToolHandler:
    """
    Simple tool handler that detects tool usage from keywords.
    No native Ollama function calling required.
    """
    
    def __init__(self, loaded_tools: Dict):
        """
        Initialize handler.
        
        Args:
            loaded_tools: Dict of tool_name -> FeatureTool instances
        """
        self.tools = loaded_tools
        logger.info(f"SimpleToolHandler initialized with {len(self.tools)} tools")
    
    def chat_with_tools_stream(
        self,
        ollama_client,
        messages: List[Dict[str, str]],
        model: str
    ) -> Generator[str, None, None]:
        """
        Chat with automatic tool detection and execution.
        
        Detects patterns like:
        - "calculate 15 * 23"
        - "compute 100 / 4"
        - "what is 5 + 3"
        
        Args:
            ollama_client: Ollama client
            messages: Chat history
            model: Model name
            
        Yields:
            Response chunks
        """
        last_message = messages[-1]["content"].lower()
        
        # Check if user wants to use calculator
        calc_patterns = [
            r'calculate\s+(\d+)\s*([+\-*/])\s*(\d+)',
            r'compute\s+(\d+)\s*([+\-*/])\s*(\d+)',
            r'what\s+is\s+(\d+)\s*([+\-*/])\s*(\d+)',
            r'(\d+)\s*([+\-*/])\s*(\d+)',
        ]
        
        tool_used = False
        
        for pattern in calc_patterns:
            match = re.search(pattern, last_message)
            if match:
                try:
                    a = float(match.group(1))
                    operation = match.group(2)
                    b = float(match.group(3))
                    
                    # Check if we have calculator tool
                    if 'calculate' in self.tools or 'calculator' in self.tools:
                        tool_name = 'calculate' if 'calculate' in self.tools else 'calculator'
                        
                        yield f"🔧 Using tool: {tool_name}...\n\n"
                        
                        # Execute tool
                        try:
                            tool = self.tools[tool_name]
                            result = tool.execute(a=a, operation=operation, b=b)
                            
                            yield f"**Result:** {result}\n\n"
                            yield f"_(Calculated using {tool_name} tool)_"
                            
                            tool_used = True
                            return
                            
                        except Exception as e:
                            yield f"⚠️ Tool error: {str(e)}\n\n"
                            yield "Falling back to normal response...\n\n"
                            # Continue to normal chat
                            
                except (ValueError, IndexError):
                    pass  # Pattern matched but couldn't parse numbers
        
        # If no tool was used, do normal chat
        if not tool_used:
            for chunk in ollama_client.send_chat_request(
                model=model,
                messages=messages,
                stream=True
            ):
                yield chunk
