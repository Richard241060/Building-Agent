"""
Direct Claude Tool Calling with Anthropic API (WITH PARALLEL EXECUTION)
"""
import anthropic
import os
from typing import List, Dict, Any, Generator
import json

# Parallel Tool Execution
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "features" / "parallel_tool_execution" / "src"))
from parallel_executor import ParallelToolExecutor


class ClaudeToolHandler:
    """Direct Claude API tool calling handler with parallel execution."""
    
    def __init__(self, loaded_tools: Dict, parallel_execution: bool = True):
        self.tools = loaded_tools
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        
        # Parallel Tool Execution
        self.parallel_execution = parallel_execution
        if parallel_execution:
            self.parallel_executor = ParallelToolExecutor(
                max_workers=5,
                timeout_per_tool=30,
                overall_timeout=60
            )
            print("✅ Parallel Tool Execution enabled")
        else:
            self.parallel_executor = None
        
    def _convert_tools_to_anthropic_format(self) -> List[Dict]:
        """Convert BA tools to Anthropic tool format."""
        anthropic_tools = []
        
        for tool_name, tool in self.tools.items():
            try:
                manifest = tool.manifest
                tool_schema = manifest.get('tool_schema', {})
                
                anthropic_tool = {
                    "name": tool_schema.get('name', tool_name),
                    "description": tool_schema.get('description', ''),
                    "input_schema": tool_schema.get('parameters', {})
                }
                
                anthropic_tools.append(anthropic_tool)
                
            except Exception as e:
                print(f"[Claude Tools] Failed to convert {tool_name}: {e}")
        
        return anthropic_tools
    
    def chat_with_tools_stream(
        self,
        messages: List[Dict[str, str]],
        max_iterations: int = 5,
        system_prompt: str = ""
    ) -> Generator[str, None, None]:
        """Chat with Claude using tools (yields complete responses)."""
        tools = self._convert_tools_to_anthropic_format()
        
        # Use provided system prompt or extract from messages
        if not system_prompt:
            for msg in messages:
                if msg.get('role') == 'system':
                    system_prompt = msg.get('content', '')
                    break
        
        # Filter out system messages from user_messages
        user_messages = [msg for msg in messages if msg.get('role') != 'system']
        
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            try:
                # NON-STREAMING call (fixes tool_use detection)
                response = self.client.messages.create(
                    model="claude-3-5-haiku-20241022",
                    max_tokens=4096,
                    system=system_prompt if system_prompt else "You are a helpful AI assistant.",
                    messages=user_messages,
                    tools=tools
                )
                
                # Check for text content
                text_content = ""
                tool_uses = []
                
                for block in response.content:
                    if block.type == "text":
                        text_content += block.text
                    elif block.type == "tool_use":
                        tool_uses.append(block)
                
                # Yield text if any
                if text_content:
                    yield text_content
                
                # Execute tools if requested
                if tool_uses:
                    tool_results = []
                    
                    # PARALLEL EXECUTION (if enabled and multiple tools)
                    if self.parallel_execution and len(tool_uses) > 1:
                        yield f"\n\n🔧 Executing {len(tool_uses)} tools in parallel..."
                        
                        # Prepare tool calls for parallel execution
                        tool_calls = [
                            {
                                "name": tool_use.name,
                                "input": tool_use.input,
                                "id": tool_use.id
                            }
                            for tool_use in tool_uses
                        ]
                        
                        # Execute in parallel
                        parallel_result = self.parallel_executor.execute_parallel(
                            tool_calls=tool_calls,
                            tool_map=self.tools
                        )
                        
                        # Process results
                        for i, result_data in enumerate(parallel_result["results"]):
                            tool_name = result_data["tool_name"]
                            success = result_data["success"]
                            
                            if success:
                                tool_results.append({
                                    "type": "tool_result",
                                    "tool_use_id": tool_calls[i]["id"],
                                    "content": json.dumps(result_data["result"])
                                })
                                yield f" ✓ {tool_name}"
                            else:
                                error = result_data.get("error", "Unknown error")
                                tool_results.append({
                                    "type": "tool_result",
                                    "tool_use_id": tool_calls[i]["id"],
                                    "content": json.dumps({"error": error})
                                })
                                yield f" ✗ {tool_name} (error)"
                        
                        # Report speedup
                        speedup = parallel_result.get("speedup", 1.0)
                        total_time = parallel_result.get("total_time", 0)
                        yield f"\n⚡ Parallel execution: {total_time:.1f}s ({speedup:.1f}x speedup)"
                    
                    # SEQUENTIAL EXECUTION (single tool or parallel disabled)
                    else:
                        for tool_use in tool_uses:
                            tool_name = tool_use.name
                            tool_input = tool_use.input
                            
                            yield f"\n\n🔧 Using tool: {tool_name}..."
                            
                            # Execute
                            result = self._execute_tool(tool_name, tool_input)
                            
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": tool_use.id,
                                "content": json.dumps(result)
                            })
                    
                    # Add to conversation (same for both modes)
                    user_messages.append({
                        "role": "assistant",
                        "content": response.content
                    })
                    
                    user_messages.append({
                        "role": "user",
                        "content": tool_results
                    })
                    
                    # Continue iteration
                    continue
                
                # No more tools - done
                break
                
            except Exception as e:
                yield f"\n\n❌ Error: {str(e)}"
                break
    
    def _execute_tool(self, tool_name: str, arguments: Dict) -> Any:
        """Execute a tool."""
        try:
            tool = self.tools.get(tool_name)
            
            if not tool:
                return {"error": f"Tool '{tool_name}' not found"}
            
            result = tool.execute(**arguments)
            
            if isinstance(result, dict) and result.get('success'):
                return result.get('result', result)
            
            return result
            
        except Exception as e:
            return {"error": str(e)}