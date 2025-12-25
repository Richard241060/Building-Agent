"""
Groq Function Calling Integration
Uses Groq API with function calling for FAST tool usage (2-3s Cloud instead of 5-10s local Ollama)

CRITICAL: DO NOT REPLACE THIS WITH PATTERN-MATCHING!
========================================================
Pattern-matching is unreliable and doesn't scale ("Fass ohne Boden").
Always let the LLM decide which tools to use - it's smarter than regex!

Performance: Groq Cloud API = 2-3s | Ollama Local = 5-10s
Cost: ~$0.05 per 1M input tokens (extremely cheap)
"""

import json
import logging
import os
from typing import Dict, List, Any, Optional, Generator
from groq import Groq

# Import formatter
try:
    from feature_integration.formatters import ToolOutputFormatter
    FORMATTER_AVAILABLE = True
except ImportError:
    try:
        from .formatters import ToolOutputFormatter
        FORMATTER_AVAILABLE = True
    except ImportError:
        FORMATTER_AVAILABLE = False
        print("Warning: ToolOutputFormatter not available")

logger = logging.getLogger(__name__)


class GroqFunctionCalling:
    """
    Groq function calling handler for FAST tool usage.
    
    Uses Groq Cloud API (OpenAI-compatible) with native function calling.
    Much faster than local Ollama: 2-3s vs 5-10s
    
    Supports models:
    - llama-3.3-70b-versatile (BEST for tools - NEW!)
    - llama-3.1-8b-instant (fast & cheap)
    - mixtral-8x7b-32768
    """
    
    def __init__(self, loaded_tools: Dict, api_key: Optional[str] = None, model: str = "llama-3.3-70b-versatile"):
        """
        Initialize Groq function calling handler.
        
        Args:
            loaded_tools: Dict of tool_name -> FeatureTool instances
            api_key: Groq API key (default: from GROQ_API_KEY env)
            model: Groq model to use (default: llama-3.3-70b-versatile)
        """
        self.tools = loaded_tools
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not found in environment")
        
        self.client = Groq(api_key=self.api_key)
        self.model = model
        
        logger.info(f"GroqFunctionCalling initialized with {len(self.tools)} tools")
        logger.info(f"Using model: {self.model}")
        print(f"✅ Groq Function Calling: {len(self.tools)} tools | Model: {self.model}")
    
    def _get_tool_schemas(self) -> List[Dict]:
        """
        Convert FeatureTools to OpenAI/Groq function format.
        
        Groq expects OpenAI-compatible format:
        {
            "type": "function",
            "function": {
                "name": "tool_name",
                "description": "...",
                "parameters": {
                    "type": "object",
                    "properties": {...},
                    "required": [...]
                }
            }
        }
        
        Returns:
            List of tool schemas in Groq format
        """
        tool_schemas = []
        
        for tool_name, tool in self.tools.items():
            try:
                # Get tool schema from manifest
                manifest = tool.manifest
                tool_schema = manifest.get('tool_schema', {})
                
                # Convert to Groq/OpenAI format
                groq_tool = {
                    "type": "function",
                    "function": {
                        "name": tool_schema.get('name', tool_name),
                        "description": tool_schema.get('description', ''),
                        "parameters": tool_schema.get('parameters', {})
                    }
                }
                
                tool_schemas.append(groq_tool)
                logger.debug(f"Registered tool schema: {tool_name}")
                
            except Exception as e:
                logger.error(f"Failed to create schema for {tool_name}: {e}")
        
        return tool_schemas
    
    def chat_with_tools_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        max_iterations: int = 5,
        show_tool_calls: bool = False
    ) -> Generator[str, None, None]:
        """
        Chat with function calling support (streaming).
        
        Args:
            messages: Chat history
            model: Model name (default: self.model)
            max_iterations: Max tool call iterations
            show_tool_calls: Whether to show tool call details
            
        Yields:
            Response chunks and tool call notifications
        """
        tool_schemas = self._get_tool_schemas()
        current_messages = messages.copy()
        model = model or self.model
        
        for iteration in range(max_iterations):
            logger.info(f"Function calling iteration {iteration + 1}/{max_iterations}")
            
            try:
                # Send request to Groq with tools
                response = self.client.chat.completions.create(
                    model=model,
                    messages=current_messages,
                    tools=tool_schemas,
                    tool_choice="auto",
                    max_tokens=4096,
                    temperature=0.7
                )
                
                # Extract response
                message = response.choices[0].message
                content = message.content or ""
                tool_calls = message.tool_calls
                
                # If there's text content, yield it
                if content:
                    yield content
                
                # Check if there are tool calls
                if not tool_calls:
                    # No tool calls - we're done
                    logger.info("No tool calls, stream complete")
                    return
                
                # Execute tool calls
                if show_tool_calls:
                    yield f"\n\n🔧 **Using {len(tool_calls)} tool(s)...**\n\n"
                
                # Add assistant message to history (with tool calls)
                current_messages.append({
                    "role": "assistant",
                    "content": content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        }
                        for tc in tool_calls
                    ]
                })
                
                # Execute each tool
                for tool_call in tool_calls:
                    tool_name = tool_call.function.name
                    arguments_str = tool_call.function.arguments
                    
                    try:
                        arguments = json.loads(arguments_str)
                    except json.JSONDecodeError:
                        arguments = {}
                    
                    if show_tool_calls:
                        yield f"   → Calling `{tool_name}`...\n"
                    
                    # Execute tool
                    result = self._execute_tool(tool_name, arguments)
                    
                    # Add tool result to messages
                    current_messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": tool_name,
                        "content": json.dumps(result)
                    })
                    
                    if show_tool_calls:
                        result_preview = str(result)[:100]
                        yield f"   ✓ Result: {result_preview}...\n"
                
                if show_tool_calls:
                    yield "\n"
                    
            except Exception as e:
                logger.error(f"Groq API error: {e}")
                yield f"\n[ERROR] Groq API error: {str(e)}\n"
                return
        
        # Max iterations reached
        logger.warning(f"Max iterations ({max_iterations}) reached")
        if show_tool_calls:
            yield "\n⚠️ _Max tool iterations reached_\n"
    
    def _execute_tool(self, tool_name: str, arguments: Dict) -> Any:
        """
        Execute a tool by name with arguments.
        
        Args:
            tool_name: Name of the tool
            arguments: Tool arguments
            
        Returns:
            Tool execution result (formatted if formatter available)
        """
        try:
            # Find matching tool
            tool = self.tools.get(tool_name)
            
            if not tool:
                logger.error(f"Tool not found: {tool_name}")
                return {"error": f"Tool '{tool_name}' not found"}
            
            # Execute tool
            result = tool.execute(**arguments)
            
            # Check if execution was successful
            if isinstance(result, dict) and result.get('success'):
                tool_result = result.get('result')
                
                # Format output if formatter available
                if FORMATTER_AVAILABLE and tool_result:
                    formatted = ToolOutputFormatter.auto_format(tool_name, tool_result)
                    logger.info(f"Tool {tool_name} executed and formatted successfully")
                    return formatted
                
                logger.info(f"Tool {tool_name} executed successfully")
                return tool_result
            
            # Return error or raw result
            logger.info(f"Tool {tool_name} executed")
            return result
            
        except Exception as e:
            logger.error(f"Tool execution failed: {e}")
            return {"error": str(e)}


# DOCUMENTATION: Why Groq instead of pattern-matching?
# =====================================================
# 
# PROBLEM: Pattern-matching is unreliable and doesn't scale
# ---------------------------------------------------------
# User quote: "Das mit den Trigger Worten wird ein Fass ohne Boden 
#              bei meiner Phantasie, wie ich Fragen formulieren kann"
# 
# Translation: "Trigger words become a bottomless pit with my imagination
#               for how I can formulate questions"
# 
# Examples of failed patterns:
# - "Mein Name ist Richard" - needs tools but pattern missed it
# - "Kennst du noch..." - recall query but pattern missed it
# - "Was war nochmal..." - memory query but pattern missed it
# 
# SOLUTION: Let LLM decide (Groq with function calling)
# ------------------------------------------------------
# - LLM is smarter than regex - it understands intent
# - Groq is FAST: 2-3s cloud API vs 5-10s local Ollama
# - Groq is CHEAP: ~$0.05 per 1M tokens
# - Groq supports ALL llama-3.x models with function calling
# 
# PERFORMANCE COMPARISON:
# -----------------------
# Pattern Matching + Ollama:  5-10s (local CPU)
# Groq Function Calling:      2-3s (cloud API)
# 
# COST COMPARISON:
# ----------------
# Groq llama-3.3-70b: $0.59 per 1M input tokens
# Average query:      ~500 tokens = $0.0003
# Monthly usage:      1000 queries = $0.30
# 
# LESSON: Always let LLM decide - don't use pattern-matching!
# ============================================================
