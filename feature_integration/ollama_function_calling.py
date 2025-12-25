"""
Proper Ollama Function Calling Integration
Uses native Ollama function calling for supported models
WITH AUTOMATIC OUTPUT FORMATTING
"""

import json
import logging
from typing import Dict, List, Any, Optional, Generator
import requests

# Import formatter
try:
    from feature_integration.formatters import ToolOutputFormatter
    FORMATTER_AVAILABLE = True
except ImportError:
    try:
        # Try relative import
        from .formatters import ToolOutputFormatter
        FORMATTER_AVAILABLE = True
    except ImportError:
        FORMATTER_AVAILABLE = False
        print("Warning: ToolOutputFormatter not available")

logger = logging.getLogger(__name__)


class OllamaFunctionCalling:
    """
    Proper Ollama function calling handler.
    
    Works with models that support function calling:
    - llama3.1:8b, llama3.1:70b
    - llama3.2:1b, llama3.2:3b
    - mistral-nemo
    - etc.
    """
    
    def __init__(self, ollama_client, loaded_tools: Dict, base_url: str = "http://localhost:11434"):
        """
        Initialize function calling handler.
        
        Args:
            ollama_client: OllamaClient instance (for fallback)
            loaded_tools: Dict of tool_name -> FeatureTool instances
            base_url: Ollama API base URL
        """
        self.ollama_client = ollama_client
        self.tools = loaded_tools
        self.base_url = base_url
        self.chat_endpoint = f"{base_url}/api/chat"
        
        logger.info(f"OllamaFunctionCalling initialized with {len(self.tools)} tools")
    
    def _get_tool_schemas(self) -> List[Dict]:
        """
        Convert FeatureTools to Ollama tool format.
        
        Ollama expects:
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
            List of tool schemas in Ollama format
        """
        tool_schemas = []
        
        for tool_name, tool in self.tools.items():
            try:
                # Get tool schema from manifest
                manifest = tool.manifest
                tool_schema = manifest.get('tool_schema', {})
                
                # Convert to Ollama format
                ollama_tool = {
                    "type": "function",
                    "function": {
                        "name": tool_schema.get('name', tool_name),
                        "description": tool_schema.get('description', ''),
                        "parameters": tool_schema.get('parameters', {})
                    }
                }
                
                tool_schemas.append(ollama_tool)
                logger.debug(f"Registered tool schema: {tool_name}")
                
            except Exception as e:
                logger.error(f"Failed to create schema for {tool_name}: {e}")
        
        return tool_schemas
    
    def chat_with_tools(
        self,
        messages: List[Dict[str, str]],
        model: str,
        max_iterations: int = 5
    ) -> Dict[str, Any]:
        """
        Chat with function calling support (non-streaming).
        
        Args:
            messages: Chat history
            model: Model name (must support function calling)
            max_iterations: Max tool call iterations
            
        Returns:
            Final response dict
        """
        tool_schemas = self._get_tool_schemas()
        current_messages = messages.copy()
        
        for iteration in range(max_iterations):
            logger.info(f"Function calling iteration {iteration + 1}/{max_iterations}")
            
            # Send request with tools
            response = self._send_request(
                model=model,
                messages=current_messages,
                tools=tool_schemas
            )
            
            # Check if model wants to call tools
            message = response.get('message', {})
            tool_calls = message.get('tool_calls', [])
            
            if not tool_calls:
                # No tool calls - return final response
                logger.info("No tool calls, returning response")
                return response
            
            # Execute tool calls
            logger.info(f"Executing {len(tool_calls)} tool calls")
            
            # Add assistant message with tool calls to history
            current_messages.append(message)
            
            # Execute each tool and add results
            for tool_call in tool_calls:
                function = tool_call.get('function', {})
                tool_name = function.get('name')
                arguments = function.get('arguments', {})
                
                logger.info(f"Calling tool: {tool_name} with {arguments}")
                
                # Execute tool
                result = self._execute_tool(tool_name, arguments)
                
                # Add tool result to messages
                current_messages.append({
                    "role": "tool",
                    "content": json.dumps(result)
                })
        
        # Max iterations reached
        logger.warning(f"Max iterations ({max_iterations}) reached")
        return response
    
    def chat_with_tools_stream(
        self,
        messages: List[Dict[str, str]],
        model: str,
        max_iterations: int = 5,
        show_tool_calls: bool = False  # NEW: Option to hide tool calls
    ) -> Generator[str, None, None]:
        """
        Chat with function calling support (streaming).
        
        Args:
            messages: Chat history
            model: Model name
            max_iterations: Max tool call iterations
            show_tool_calls: Whether to show tool call details (default: False)
            
        Yields:
            Response chunks and tool call notifications
        """
        tool_schemas = self._get_tool_schemas()
        current_messages = messages.copy()
        
        for iteration in range(max_iterations):
            logger.info(f"Function calling iteration {iteration + 1}/{max_iterations}")
            
            # Send streaming request with tools
            response_text = ""
            tool_calls_buffer = []
            
            for chunk in self._send_request_stream(
                model=model,
                messages=current_messages,
                tools=tool_schemas
            ):
                # Check if this chunk contains tool calls
                if chunk.get('message', {}).get('tool_calls'):
                    tool_calls_buffer = chunk['message']['tool_calls']
                    break
                
                # Regular text response
                content = chunk.get('message', {}).get('content', '')
                if content:
                    response_text += content
                    yield content
            
            # Check if there were tool calls
            if not tool_calls_buffer:
                # No tool calls - we're done
                logger.info("No tool calls, stream complete")
                return
            
            # Execute tool calls (silently if show_tool_calls=False)
            if show_tool_calls:
                yield f"\n\n🔧 **Using {len(tool_calls_buffer)} tool(s)...**\n\n"
            
            # Add assistant message to history
            current_messages.append({
                "role": "assistant",
                "content": response_text,
                "tool_calls": tool_calls_buffer
            })
            
            # Execute each tool
            for tool_call in tool_calls_buffer:
                function = tool_call.get('function', {})
                tool_name = function.get('name')
                arguments = function.get('arguments', {})
                
                if show_tool_calls:
                    yield f"   → Calling `{tool_name}`...\n"
                
                # Execute tool
                result = self._execute_tool(tool_name, arguments)
                
                # Add result to messages
                current_messages.append({
                    "role": "tool",
                    "content": json.dumps(result)
                })
                
                if show_tool_calls:
                    yield f"   ✓ Result: {result}\n"
            
            if show_tool_calls:
                yield "\n"
        
        # Max iterations reached
        logger.warning(f"Max iterations ({max_iterations}) reached")
        if show_tool_calls:
            yield "\n⚠️ _Max tool iterations reached_\n"
    
    def _send_request(
        self,
        model: str,
        messages: List[Dict],
        tools: List[Dict]
    ) -> Dict[str, Any]:
        """
        Send non-streaming request to Ollama.
        
        Args:
            model: Model name
            messages: Message history
            tools: Tool schemas
            
        Returns:
            Response dict
        """
        # Add system prompt for intelligent tool usage
        enhanced_messages = self._add_tool_system_prompt(messages)
        
        payload = {
            "model": model,
            "messages": enhanced_messages,
            "stream": False,
            "tools": tools
        }
        
        try:
            response = requests.post(
                self.chat_endpoint,
                json=payload,
                timeout=300
            )
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Ollama request failed: {e}")
            raise
    
    def _send_request_stream(
        self,
        model: str,
        messages: List[Dict],
        tools: List[Dict]
    ) -> Generator[Dict, None, None]:
        """
        Send streaming request to Ollama.
        
        Args:
            model: Model name
            messages: Message history
            tools: Tool schemas
            
        Yields:
            Response chunks
        """
        # Add system prompt for intelligent tool usage
        enhanced_messages = self._add_tool_system_prompt(messages)
        
        payload = {
            "model": model,
            "messages": enhanced_messages,
            "stream": True,
            "tools": tools
        }
        
        try:
            response = requests.post(
                self.chat_endpoint,
                json=payload,
                stream=True,
                timeout=300
            )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        yield chunk
                    except json.JSONDecodeError:
                        continue
                        
        except Exception as e:
            logger.error(f"Ollama streaming request failed: {e}")
            raise
    
    def _execute_tool(self, tool_name: str, arguments: Dict) -> Any:
        """
        Execute a tool by name with arguments.
        WITH TYPE COERCION for Llama3.1 parameter issues.
        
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
            
            # TYPE COERCION: Fix common Llama3.1 parameter type issues
            coerced_args = self._coerce_argument_types(tool_name, arguments)
            
            # Execute tool with coerced arguments
            result = tool.execute(**coerced_args)
            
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
    
    def _coerce_argument_types(self, tool_name: str, arguments: Dict) -> Dict:
        """
        Coerce argument types to match tool schema.
        Fixes common issues where Llama3.1 generates wrong types.
        
        Examples:
        - "5" (string) → 5 (integer)
        - "true" (string) → True (boolean)
        - "3.14" (string) → 3.14 (float)
        
        Args:
            tool_name: Name of the tool
            arguments: Raw arguments from model
            
        Returns:
            Coerced arguments with correct types
        """
        tool = self.tools.get(tool_name)
        if not tool:
            return arguments
        
        # Get parameter schema
        manifest = tool.manifest
        tool_schema = manifest.get('tool_schema', {})
        params_schema = tool_schema.get('parameters', {})
        properties = params_schema.get('properties', {})
        
        coerced = {}
        
        for arg_name, arg_value in arguments.items():
            # Get expected type from schema
            if arg_name not in properties:
                # Unknown parameter - keep as is
                coerced[arg_name] = arg_value
                continue
            
            expected_type = properties[arg_name].get('type')
            
            # Skip if no type specified
            if not expected_type:
                coerced[arg_name] = arg_value
                continue
            
            # Coerce based on expected type
            try:
                if expected_type == 'integer':
                    coerced[arg_name] = int(arg_value) if arg_value is not None else None
                elif expected_type == 'number':
                    coerced[arg_name] = float(arg_value) if arg_value is not None else None
                elif expected_type == 'boolean':
                    if isinstance(arg_value, str):
                        coerced[arg_name] = arg_value.lower() in ('true', '1', 'yes')
                    else:
                        coerced[arg_name] = bool(arg_value)
                elif expected_type == 'string':
                    coerced[arg_name] = str(arg_value) if arg_value is not None else None
                elif expected_type == 'array':
                    # Keep arrays as-is (usually already correct)
                    coerced[arg_name] = arg_value
                elif expected_type == 'object':
                    # Keep objects as-is
                    coerced[arg_name] = arg_value
                else:
                    # Unknown type - keep as is
                    coerced[arg_name] = arg_value
                    
                # Log coercion if type changed
                if type(arg_value) != type(coerced[arg_name]):
                    logger.info(f"Coerced {arg_name}: {type(arg_value).__name__} → {type(coerced[arg_name]).__name__}")
                    
            except (ValueError, TypeError) as e:
                logger.warning(f"Failed to coerce {arg_name} to {expected_type}: {e}")
                coerced[arg_name] = arg_value  # Keep original on error
        
        return coerced

    
    def check_model_support(self, model: str) -> bool:
        """
        Check if a model supports function calling.
        
        Args:
            model: Model name
            
        Returns:
            True if model supports function calling
        """
        # Known models with function calling support
        supported_models = [
            "llama3.1",
            "llama3.2",
            "mistral-nemo",
            "qwen2.5",  # Actually qwen2.5 DOES support it!
        ]
        
        return any(supported in model.lower() for supported in supported_models)
    
    def _add_tool_system_prompt(self, messages: List[Dict]) -> List[Dict]:
        """
        Add intelligent system prompt for tool usage.
        
        Args:
            messages: Original message list
            
        Returns:
            Enhanced message list with system prompt
        """
        # Check if system prompt already exists
        has_system = any(msg.get('role') == 'system' for msg in messages)
        
        if has_system:
            return messages  # Don't add if already exists
        
        system_prompt = """
Du bist ein intelligenter KI-Assistent mit Zugang zu speziellen Tools. Nutze diese Tools klug:

🧠 **MEMORY/RAG SYSTEM:**
- **remember_document**: Speichere Informationen direkt mit dem 'content' Parameter (KEIN file_path nötig!)
- **recall_information**: Suche nach gespeicherten Informationen
- **list_documents**: Zeige alle gespeicherten Dokumente
- **forget_document**: Lösche Dokumente
- **get_memory_stats**: Status des Memory Systems

🌐 **WEB SEARCH SYSTEM:**
- **search_web**: Websuche mit Brave Search API (NUTZE bei "Suche nach..." oder aktuellen Informationen!)
- **fetch_url**: URL-Inhalte abrufen
- **search_and_fetch**: Suchen + Top-Ergebnisse vollständig abrufen

📁 **FILESYSTEM TOOLS:**
- **list_directory**: Liste Verzeichnisinhalte (nur bei expliziter Anfrage)
- **read_file**: Lies Dateien (nur existierende Pfade!)
- **get_file_info**: Dateiinfos
- **search_files**: Datei-Suche

⚠️ **WICHTIGE REGELN:**
1. **NIEMALS erfundene Dateipfade verwenden!**
2. **Für Informationen speichern: remember_document mit 'content' Parameter**
3. **Bei "merke dir das" oder "vergiss nicht" → remember_document(content=\"...\")** 
4. **Bei "kennst du noch" oder "erinnerst du dich" → recall_information**
5. **Filesystem Tools nur bei expliziter Datei/Ordner-Anfrage**

💾 **BEISPIEL - Information speichern:**
Nutzer: "Merke dir: Wir duzen uns. Geheimwort: Rosebud"
Du: remember_document(content=\"Vereinbarung: Wir duzen uns ab sofort. Geheimwort: Rosebud\")

🔍 **BEISPIEL - Information abrufen:**
Nutzer: "Kennst du unser Geheimwort noch?"
Du: recall_information(query=\"Geheimwort\")
"""
        
        enhanced_messages = [
            {"role": "system", "content": system_prompt}
        ] + messages
        
        return enhanced_messages
    
    def _handle_memory_query_3level(self, user_query: str) -> str:
        """
        3-Level Memory Query Handler:
        Level 1: Function Calling (current approach)
        Level 2: Prompt Engineering (direct context injection) 
        Level 3: Claude Fallback (future)
        """
        # Level 1: Try function calling first (current model: llama3.1)
        try:
            # First try normal function calling approach
            response_text = ""
            messages = [{"role": "user", "content": user_query}]
            
            for chunk in self.tool_handler.chat_with_tools_stream(
                messages=self.chat_history,
                model=self.model_manager.current_model,
                max_iterations=3,
                show_tool_calls=False
            ):
                response_text += chunk
            
            # Check if we got a meaningful response (not just "keine Informationen")
            if response_text and len(response_text) > 20 and "keine informationen" not in response_text.lower():
                return f"[Level 1 - Function Calling] {response_text}"
                
        except Exception as e:
            print(f"Level 1 failed: {e}")
        
        # Level 2: Prompt Engineering (direct context injection)
        try:
            return self._try_prompt_engineering(user_query)
        except Exception as e:
            print(f"Level 2 failed: {e}") 
        
        # Level 3: Claude Fallback (TODO: implement later)
        return "Entschuldigung, ich kann diese Information nicht in meinem Gedächtnis finden. Möglicherweise wurde sie noch nicht gespeichert."
    
    def _try_prompt_engineering(self, user_query: str) -> str:
        """
        Level 2: Direct context injection into user message
        """
        # Get RAG context using memory tools
        try:
            from features.memory_rag_system.src.memory_tools import MemoryTools
            memory = MemoryTools()
            
            # Search for relevant information
            search_result = memory.recall_information(query=user_query)
            
            if not search_result.get('success') or not search_result.get('results'):
                return f"[Level 2] Keine relevanten Informationen im Gedächtnis gefunden."
            
            # Build context string from results
            context_parts = []
            for i, result in enumerate(search_result['results'][:3]):  # Top 3 results
                content = result.get('content', '')[:300]  # Limit length
                context_parts.append(f"Info {i+1}: {content}")
            
            context_string = "\n".join(context_parts)
            
            # Create enhanced prompt with direct context
            enhanced_prompt = f"""Hier sind relevante Informationen aus unseren früheren Gesprächen:

{context_string}

---

Basierend auf diesen Informationen, beantworte bitte:
{user_query}

Nutze die Informationen oben um zu antworten. Falls sie die Antwort enthalten, gib sie direkt an."""
            
            # Send to Ollama with enhanced prompt
            messages = [{"role": "user", "content": enhanced_prompt}]
            
            response = ""
            for chunk in self.ollama_client.send_chat_request(
                model=self.model_manager.current_model,
                messages=messages
            ):
                response += chunk
            
            return f"[Level 2 - Prompt Engineering] {response.strip()}"
            
        except Exception as e:
            return f"[Level 2 Error] {str(e)}"
