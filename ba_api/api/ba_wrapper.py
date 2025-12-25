"""
Building Agent (BA) integration wrapper - FIXED VERSION
Synchronous wrapper for BA1.0 with proper error handling
"""

import sys
import time
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path

# Add BA directory to path
BA_PATH = Path("E:/Building_Agent")
if str(BA_PATH) not in sys.path:
    sys.path.insert(0, str(BA_PATH))

logger = logging.getLogger(__name__)


class BAWrapper:
    """Wrapper class for Building Agent integration"""

    def __init__(self):
        """Initialize BA wrapper"""
        self.ba_instance = None
        self.start_time = time.time()
        self._initialize_ba()

    def _initialize_ba(self) -> None:
        """Initialize BA instance"""
        try:
            # Import BA class
            from ba1_0_v3_with_tools import BA10
            
            # Create BA instance (initialization happens in __init__)
            self.ba_instance = BA10()
            
            logger.info("BA instance initialized successfully")

        except ImportError as e:
            logger.error(f"Failed to import BA module: {e}")
            logger.warning("BA wrapper running in mock mode")
            self.ba_instance = None
        except Exception as e:
            logger.error(f"Failed to initialize BA: {e}")
            self.ba_instance = None

    def is_available(self) -> bool:
        """Check if BA is available"""
        return self.ba_instance is not None

    def chat(
        self,
        message: str,
        history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Send chat message to BA (SYNCHRONOUS)
        
        Args:
            message: User message
            history: Chat history in format [{"role": "user", "content": "..."}]
        
        Returns:
            Dict with response and metadata
        """
        if not self.is_available():
            return {
                "response": "BA system is currently unavailable. Please try again later.",
                "tool_calls": [],
                "metadata": {"mode": "mock"}
            }

        try:
            # Convert history format if needed
            # API format: [{"role": "user", "content": "..."}]
            # BA format: [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
            
            gradio_history = []
            if history:
                for msg in history:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    gradio_history.append({"role": role, "content": content})
            
            # BA.chat() returns a generator that yields history updates
            # We need to consume it completely to get the final response
            final_history = gradio_history
            for updated_history in self.ba_instance.chat(message, gradio_history):
                final_history = updated_history
            
            # Extract the last assistant message
            response_text = ""
            if final_history and len(final_history) > 0:
                last_msg = final_history[-1]
                if last_msg.get("role") == "assistant":
                    response_text = last_msg.get("content", "")
            
            return {
                "response": response_text,
                "tool_calls": [],  # BA doesn't expose tool calls in API format yet
                "metadata": {
                    "timestamp": datetime.utcnow().isoformat(),
                    "model": getattr(self.ba_instance.model_manager, 'current_model', 'unknown')
                }
            }

        except Exception as e:
            logger.exception(f"Error in BA chat: {e}")
            return {
                "response": f"Error processing request: {str(e)}",
                "tool_calls": [],
                "metadata": {"error": str(e)}
            }

    def execute_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute a specific tool (SYNCHRONOUS)
        
        Args:
            tool_name: Name of the tool to execute
            parameters: Tool parameters
        
        Returns:
            Dict with execution result
        """
        if not self.is_available():
            return {
                "success": False,
                "result": None,
                "error": "BA system is not available",
                "execution_time": 0.0
            }

        start_time = time.time()

        try:
            # Check if BA has loaded_tools (consistent with get_available_tools)
            if not hasattr(self.ba_instance, 'loaded_tools'):
                return {
                    "success": False,
                    "result": None,
                    "error": "Tools not loaded in BA instance",
                    "execution_time": time.time() - start_time
                }
            
            loaded_tools = self.ba_instance.loaded_tools
            if tool_name not in loaded_tools:
                return {
                    "success": False,
                    "result": None,
                    "error": f"Tool '{tool_name}' not found",
                    "execution_time": time.time() - start_time
                }
            
            # Execute the tool
            tool = loaded_tools[tool_name]
            if hasattr(tool, 'execute'):
                result = tool.execute(**parameters)
            elif callable(tool):
                result = tool(**parameters)
            else:
                return {
                    "success": False,
                    "result": None,
                    "error": f"Tool '{tool_name}' is not executable",
                    "execution_time": time.time() - start_time
                }
            
            execution_time = time.time() - start_time
            
            return {
                "success": True,
                "result": result,
                "error": None,
                "execution_time": execution_time
            }

        except Exception as e:
            execution_time = time.time() - start_time
            logger.exception(f"Error executing tool {tool_name}: {e}")

            return {
                "success": False,
                "result": None,
                "error": str(e),
                "execution_time": execution_time
            }

    def get_available_tools(self) -> List[Dict[str, Any]]:
        """
        Get list of available tools
        
        Returns:
            List of tool information dicts
        """
        if not self.is_available():
            return []

        try:
            # BA10 stores loaded_tools directly on instance (not in tool_handler)
            if not hasattr(self.ba_instance, 'loaded_tools'):
                logger.warning("BA instance has no loaded_tools attribute")
                return []
            
            loaded_tools = self.ba_instance.loaded_tools
            if not loaded_tools:
                logger.info("No tools loaded in BA instance")
                return []
            
            # Format tools list
            formatted_tools = []
            for tool_name, tool in loaded_tools.items():
                tool_info = {
                    "name": tool_name,
                    "description": "",
                    "parameters": {},
                    "category": None
                }
                
                # Try to get tool schema from manifest
                if hasattr(tool, 'manifest'):
                    manifest = tool.manifest
                    if 'tool_schema' in manifest:
                        schema = manifest['tool_schema']
                        tool_info["description"] = schema.get('description', '')
                        tool_info["parameters"] = schema.get('parameters', {})
                        tool_info["category"] = manifest.get('category')
                
                formatted_tools.append(tool_info)
            
            return formatted_tools

        except Exception as e:
            logger.exception(f"Error getting tools: {e}")
            return []

    def get_status(self) -> Dict[str, Any]:
        """
        Get BA system status
        
        Returns:
            Dict with status information
        """
        uptime = time.time() - self.start_time

        status = {
            "ba_status": "operational" if self.is_available() else "unavailable",
            "uptime": uptime,
            "tool_count": len(self.get_available_tools()),
            "ba_initialized": self.ba_instance is not None,
        }

        # Add BA-specific status if available
        if self.is_available():
            try:
                # Get model info
                if hasattr(self.ba_instance, 'model_manager'):
                    model_manager = self.ba_instance.model_manager
                    status["current_model"] = getattr(model_manager, 'current_model', 'unknown')
                
                # Get conversation logger stats
                if hasattr(self.ba_instance, 'conversation_logger'):
                    conv_logger = self.ba_instance.conversation_logger
                    if conv_logger:
                        try:
                            stats = conv_logger.get_statistics()
                            status["conversation_stats"] = stats
                        except:
                            pass
                
            except Exception as e:
                logger.warning(f"Error getting BA status details: {e}")

        return status

    def get_uptime(self) -> float:
        """Get system uptime in seconds"""
        return time.time() - self.start_time


# Global BA wrapper instance
_ba_wrapper_instance = None


def get_ba_wrapper() -> BAWrapper:
    """Get BA wrapper instance (singleton)"""
    global _ba_wrapper_instance
    if _ba_wrapper_instance is None:
        _ba_wrapper_instance = BAWrapper()
    return _ba_wrapper_instance
