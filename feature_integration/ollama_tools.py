"""
Ollama Tool Handler Module

Handles integration with Ollama's function calling capabilities.
"""

import json
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class OllamaToolHandler:
    """
    Handles Ollama function calling integration with tool registry.
    """

    def __init__(self, ollama_client, tool_registry):
        """
        Initialize the OllamaToolHandler.

        Args:
            ollama_client: Ollama client instance
            tool_registry: ToolRegistry instance with registered tools
        """
        self.ollama = ollama_client
        self.registry = tool_registry
        logger.info("OllamaToolHandler initialized")

    def send_chat_with_tools(
        self,
        messages: List[Dict[str, str]],
        model: str = "llama3.2",
        tools: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """
        Send chat request to Ollama with tool definitions.

        Args:
            messages: List of chat messages
            model: Model name to use
            tools: List of tool schemas (if None, uses all registered tools)

        Returns:
            Response dictionary with potential tool calls
        """
        try:
            # Get tools from registry if not provided
            if tools is None:
                tools = self.registry.get_all_tool_schemas()

            logger.debug(f"Sending chat with {len(tools)} tools available")

            # Prepare request
            request_data = {
                "model": model,
                "messages": messages,
                "stream": False,
            }

            # Add tools if available
            if tools:
                request_data["tools"] = tools

            # Send request to Ollama
            response = self.ollama.chat(**request_data)

            # Check for tool calls in response
            if self._has_tool_calls(response):
                logger.info("Response contains tool calls")

            return response

        except Exception as e:
            logger.error(f"Error in send_chat_with_tools: {e}")
            raise

    def execute_tool_call(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool call and return the result.

        Args:
            tool_name: Name of the tool to execute
            parameters: Parameters to pass to the tool

        Returns:
            Dictionary with execution result:
            {
                "success": bool,
                "result": Any,
                "error": Optional[str]
            }
        """
        try:
            logger.info(f"Executing tool call: {tool_name} with params: {parameters}")

            # Execute tool via registry
            result = self.registry.execute_tool(tool_name, **parameters)

            logger.info(f"Tool {tool_name} executed successfully")
            return result

        except Exception as e:
            error_msg = f"Tool execution failed: {str(e)}"
            logger.error(error_msg)
            return {"success": False, "result": None, "error": error_msg}

    def process_tool_calls(
        self, response: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Process all tool calls from an Ollama response.

        Args:
            response: Ollama response containing tool calls

        Returns:
            List of tool execution results
        """
        tool_calls = self._extract_tool_calls(response)
        results = []

        for tool_call in tool_calls:
            tool_name = tool_call.get("function", {}).get("name")
            parameters = tool_call.get("function", {}).get("arguments", {})

            # Parse arguments if they're a string
            if isinstance(parameters, str):
                try:
                    parameters = json.loads(parameters)
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse tool parameters: {parameters}")
                    parameters = {}

            result = self.execute_tool_call(tool_name, parameters)
            results.append(
                {
                    "tool_call_id": tool_call.get("id"),
                    "tool_name": tool_name,
                    "result": result,
                }
            )

        return results

    def create_tool_result_message(
        self, tool_results: List[Dict[str, Any]]
    ) -> List[Dict[str, str]]:
        """
        Creates message objects for tool results to send back to Ollama.

        Args:
            tool_results: List of tool execution results

        Returns:
            List of message dictionaries for Ollama
        """
        messages = []

        for tool_result in tool_results:
            messages.append(
                {
                    "role": "tool",
                    "content": json.dumps(tool_result["result"]),
                    "tool_call_id": tool_result.get("tool_call_id", ""),
                }
            )

        return messages

    def chat_with_tool_loop(
        self,
        messages: List[Dict[str, str]],
        model: str = "llama3.2",
        max_iterations: int = 5,
    ) -> Dict[str, Any]:
        """
        Complete chat loop with automatic tool calling.

        Args:
            messages: Initial chat messages
            model: Model name to use
            max_iterations: Maximum number of tool call iterations

        Returns:
            Final response after all tool calls are processed
        """
        current_messages = messages.copy()
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            logger.debug(f"Chat iteration {iteration}/{max_iterations}")

            # Send chat with tools
            response = self.send_chat_with_tools(current_messages, model=model)

            # Check if model wants to call tools
            if not self._has_tool_calls(response):
                logger.debug("No tool calls in response, returning final answer")
                return response

            # Process tool calls
            tool_results = self.process_tool_calls(response)

            # Add assistant message with tool calls to history
            assistant_message = {
                "role": "assistant",
                "content": response.get("message", {}).get("content", ""),
            }
            if "tool_calls" in response.get("message", {}):
                assistant_message["tool_calls"] = response["message"]["tool_calls"]

            current_messages.append(assistant_message)

            # Add tool results to history
            tool_messages = self.create_tool_result_message(tool_results)
            current_messages.extend(tool_messages)

            logger.debug(f"Processed {len(tool_results)} tool calls")

        logger.warning(f"Reached max iterations ({max_iterations})")
        return response

    def _has_tool_calls(self, response: Dict[str, Any]) -> bool:
        """
        Check if response contains tool calls.

        Args:
            response: Ollama response

        Returns:
            True if response has tool calls
        """
        message = response.get("message", {})
        return "tool_calls" in message and len(message["tool_calls"]) > 0

    def _extract_tool_calls(self, response: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract tool calls from Ollama response.

        Args:
            response: Ollama response

        Returns:
            List of tool call dictionaries
        """
        message = response.get("message", {})
        return message.get("tool_calls", [])

    def get_available_tools(self) -> List[str]:
        """
        Get list of available tool names.

        Returns:
            List of tool names
        """
        return self.registry.get_tool_names()

    def get_tool_schema(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get schema for a specific tool.

        Args:
            tool_name: Name of the tool

        Returns:
            Tool schema dictionary or None if not found
        """
        return self.registry.get_tool_schema(tool_name)