"""
Claude API Function Calling Handler
Replaces Ollama/Groq with Claude API for reliable tool calling
"""

import json
import os
from typing import List, Dict, Any, Generator
from anthropic import Anthropic


class ClaudeFunctionCalling:
    """
    Handler for Claude API function calling.
    Converts BA tools to Claude format and executes them.
    """
    
    def __init__(self, loaded_tools: Dict[str, Any], api_key: str = None):
        """
        Initialize Claude function calling handler.
        
        Args:
            loaded_tools: Dictionary of tool_name -> tool_object
            api_key: Anthropic API key (defaults to env var)
        """
        self.loaded_tools = loaded_tools
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment")
        
        self.client = Anthropic(api_key=self.api_key)
        
        # Convert BA tools to Claude format
        self.claude_tools = self._convert_tools_to_claude_format()
    
    def _convert_tools_to_claude_format(self) -> List[Dict[str, Any]]:
        """
        Convert BA tools to Claude API tool format.
        
        Claude expects:
        {
            "name": "tool_name",
            "description": "What the tool does",
            "input_schema": {
                "type": "object",
                "properties": {...},
                "required": [...]
            }
        }
        """
        claude_tools = []
        
        for tool_name, tool_obj in self.loaded_tools.items():
            # Get tool metadata
            metadata = getattr(tool_obj, 'metadata', {})
            
            claude_tool = {
                "name": tool_name,
                "description": metadata.get('description', f"Execute {tool_name}"),
                "input_schema": {
                    "type": "object",
                    "properties": metadata.get('parameters', {}),
                    "required": metadata.get('required', [])
                }
            }
            
            claude_tools.append(claude_tool)
        
        return claude_tools
    
    def _execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool and return result.
        
        Args:
            tool_name: Name of the tool to execute
            tool_input: Parameters for the tool
            
        Returns:
            Tool execution result
        """
        if tool_name not in self.loaded_tools:
            return {
                "success": False,
                "error": f"Tool {tool_name} not found"
            }
        
        try:
            tool = self.loaded_tools[tool_name]
            
            # Check if tool has execute method
            if hasattr(tool, 'execute'):
                result = tool.execute(**tool_input)
            elif callable(tool):
                result = tool(**tool_input)
            else:
                return {
                    "success": False,
                    "error": f"Tool {tool_name} is not callable"
                }
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Tool execution failed: {str(e)}"
            }
    
    def chat_with_tools_stream(
        self,
        messages: List[Dict[str, str]],
        model: str = "claude-sonnet-4-20250514",
        max_iterations: int = 5,
        show_tool_calls: bool = False
    ) -> Generator[str, None, None]:
        """
        Stream chat with automatic tool calling.
        
        Args:
            messages: Chat history (role: system/user/assistant)
            model: Claude model to use
            max_iterations: Max tool calling loops
            show_tool_calls: Show tool execution debug info
            
        Yields:
            Response chunks as they arrive
        """
        # Convert messages to Claude format (remove system from messages list)
        system_message = None
        claude_messages = []
        
        for msg in messages:
            if msg['role'] == 'system':
                system_message = msg['content']
            else:
                claude_messages.append({
                    "role": msg['role'],
                    "content": msg['content']
                })
        
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            # Call Claude API with tools
            try:
                response = self.client.messages.create(
                    model=model,
                    max_tokens=8192,  # Erhöht von 4096 für große Analysen
                    system=system_message if system_message else "",
                    messages=claude_messages,
                    tools=self.claude_tools if self.claude_tools else None
                )
                
                # Check stop reason
                if response.stop_reason == "end_turn":
                    # No tool calls, just text response
                    for block in response.content:
                        if block.type == "text":
                            yield block.text
                    break
                
                elif response.stop_reason == "tool_use":
                    # Claude wants to use tools
                    tool_results = []
                    
                    for block in response.content:
                        if block.type == "text":
                            # Yield any text before tool use
                            if block.text.strip():
                                yield block.text
                        
                        elif block.type == "tool_use":
                            tool_name = block.name
                            tool_input = block.input
                            tool_use_id = block.id
                            
                            if show_tool_calls:
                                yield f"\n[🔧 Tool: {tool_name}]\n"
                            
                            # Execute tool
                            result = self._execute_tool(tool_name, tool_input)
                            
                            if show_tool_calls:
                                yield f"[✅ Result: {json.dumps(result, indent=2)}]\n\n"
                            
                            # Store result for next API call
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": tool_use_id,
                                "content": json.dumps(result)
                            })
                    
                    # Add assistant message with tool_use to history
                    claude_messages.append({
                        "role": "assistant",
                        "content": response.content
                    })
                    
                    # Add tool results as user message
                    claude_messages.append({
                        "role": "user",
                        "content": tool_results
                    })
                    
                    # Continue loop to get final response
                    continue
                
                else:
                    # Unknown stop reason
                    yield f"\n[Warning: Unknown stop reason: {response.stop_reason}]\n"
                    break
                    
            except Exception as e:
                yield f"\n[ERROR: Claude API call failed: {str(e)}]\n"
                break
        
        if iteration >= max_iterations:
            yield f"\n[Warning: Max iterations ({max_iterations}) reached]\n"
    
    def chat_with_tools(
        self,
        messages: List[Dict[str, str]],
        model: str = "claude-sonnet-4-20250514",
        max_iterations: int = 5
    ) -> str:
        """
        Non-streaming version of chat_with_tools.
        
        Args:
            messages: Chat history
            model: Claude model to use
            max_iterations: Max tool calling loops
            
        Returns:
            Complete response as string
        """
        response_text = ""
        for chunk in self.chat_with_tools_stream(messages, model, max_iterations, show_tool_calls=False):
            response_text += chunk
        return response_text
