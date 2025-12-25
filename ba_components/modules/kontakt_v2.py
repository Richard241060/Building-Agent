"""Kontakt Module v2.1 - WITH IMPROVED PARAMETER EXTRACTION

Primary user interface module with LLM-based tool selection.

Changes from v2.0:
- Improved prompt with tool schemas for parameter extraction
- Better examples showing how to extract parameters from user requests
- Two-stage approach: tool selection + parameter extraction
"""

import os
import json
import requests
from typing import Dict, Any, Optional, List
from uuid import uuid4


class KontaktModul:
    """
    Kontakt Module v2.1 - Conversational Specialist with ToolService.
    
    Handles:
    - Natural dialogue
    - Tool discovery and execution (via ToolService)
    - Memory storage and recall (via MemoryManager)
    - User-friendly explanations
    
    Phase 2.3.1: Improved parameter extraction for tool calls.
    """
    
    def __init__(
        self,
        model: str = "llama3.1:8b",
        fallback_model: str = "qwen2.5:7b",
        tool_service: Optional[Any] = None,
        memory_manager: Optional[Any] = None
    ):
        """Initialize Kontakt module v2.1."""
        self.model = model
        self.fallback_model = fallback_model
        self.ollama_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.active_model = None
        
        self.tool_service = tool_service
        self.memory_manager = memory_manager
        
        print(f"[Kontakt v2.1] Initialized with model: {model}")
        if tool_service:
            print(f"[Kontakt v2.1] ToolService: ENABLED (Phase 2.3)")
        if memory_manager:
            print(f"[Kontakt v2.1] Memory: ENABLED")
    
    def execute(
        self,
        task: str,
        context: Dict[str, Any],
        constraints: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute conversational task."""
        try:
            # Retrieve recent context from memory
            if self.memory_manager:
                recent_memory = self._retrieve_recent_context(task)
                context['recent_memory'] = recent_memory
            
            # Check if tools are needed via LLM decision
            tool_results = []
            if self.tool_service:
                tool_results = self._check_and_use_tools_v2(task, context)
            
            # Build messages with context and tool results
            messages = self._build_messages(task, context, constraints, tool_results)
            
            # Generate response
            response_text = self._generate_response(messages)
            
            result = {
                'success': True,
                'result': response_text,
                'metadata': {
                    'module': 'contact',
                    'model': self.active_model,
                    'tokens': len(response_text.split()),
                    'tools_used': len(tool_results) > 0,
                    'tool_count': len(tool_results)
                },
                'module_id': 'contact'
            }
            
            # Store action in memory
            if self.memory_manager:
                self._store_action(task, result)
            
            return result
            
        except Exception as e:
            print(f"[Kontakt v2.1] Error: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'result': f"Entschuldigung, ich konnte deine Nachricht nicht verarbeiten: {str(e)}",
                'metadata': {'error': str(e)},
                'module_id': 'contact'
            }
    
    def _check_and_use_tools_v2(
        self,
        task: str,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Phase 2.3.1: LLM-based tool selection with parameter extraction.
        """
        from ba_components.interfaces import ServiceContext
        
        # Step 1: Ask LLM which tools are needed WITH PARAMETERS
        tools_needed = self._ask_llm_for_tools(task, context)
        
        if not tools_needed:
            print(f"[Kontakt v2.1] No tools needed for this task")
            return []
        
        print(f"[Kontakt v2.1] LLM selected {len(tools_needed)} tool(s): {[t['tool_id'] for t in tools_needed]}")
        
        # Step 2: Execute each tool via ToolService
        tool_results = []
        
        for tool_spec in tools_needed:
            tool_id = tool_spec['tool_id']
            parameters = tool_spec.get('parameters', {})
            
            print(f"[Kontakt v2.1] Executing tool: {tool_id} with params: {parameters}")
            
            # Create ServiceContext
            service_context = ServiceContext(
                request_id=f"kontakt-{uuid4().hex[:8]}",
                session_id=context.get('session_id'),
                metadata={'source': 'kontakt', 'task': task[:100]}
            )
            
            # Execute via ToolService
            result = self.tool_service.execute_tool(
                tool_id=tool_id,
                parameters=parameters,
                context=service_context
            )
            
            # Convert ServiceResult to dict for compatibility
            tool_result = {
                'tool_id': tool_id,
                'success': result.success,
                'result': result.data if result.success else None,
                'error': result.error,
                'metadata': result.metadata
            }
            
            tool_results.append(tool_result)
            
            if result.success:
                print(f"[Kontakt v2.1] Tool '{tool_id}' executed successfully")
            else:
                print(f"[Kontakt v2.1] Tool '{tool_id}' failed: {result.error}")
        
        return tool_results
    
    def _ask_llm_for_tools(
        self,
        task: str,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Ask LLM which tools are needed WITH PARAMETERS.
        
        Phase 2.3.1: Improved with tool schemas for parameter extraction.
        """
        from ba_components.interfaces import ServiceContext
        
        # Step 1: Get available tools from ToolService
        service_context = ServiceContext(request_id=f"tool-query-{uuid4().hex[:8]}")
        tools_result = self.tool_service.list_tools(context=service_context)
        
        if not tools_result.success:
            print(f"[Kontakt v2.1] Failed to get tool list: {tools_result.error}")
            return []
        
        available_tools = tools_result.data
        
        # Step 2: Get detailed schemas for relevant tools
        # Focus on file operations, memory, and web tools
        relevant_tools = self._get_relevant_tool_schemas(available_tools, task)
        
        # Step 3: Build enhanced prompt with schemas
        prompt = f"""You are analyzing a user request to determine which tools are needed and extract parameters.

User Request: "{task}"

Available Tools with Schemas:
{relevant_tools}

Analyze the request and extract:
1. Which tools are needed (if any)?
2. What are the EXACT parameters from the user's request?

CRITICAL PARAMETER EXTRACTION RULES:
- Extract paths, filenames, content EXACTLY as mentioned by user
- For create_directory: extract "dirpath" from user's folder/directory path
- For create_file: extract "filepath" (full path) and "content" (file content)
- For ba_remember: extract "content" (what to remember) and "tags" (categories)
- DO NOT leave parameters empty - extract from user request!

Respond ONLY with valid JSON:
{{
  "needs_tools": true/false,
  "tools": [
    {{"tool_id": "tool_name", "parameters": {{"param1": "value1", "param2": "value2"}}}},
    ...
  ],
  "reasoning": "brief explanation"
}}

EXAMPLES:

Example 1 - Create Directory:
User: "Erstelle einen Ordner Test im E:\\Building_Agent Verzeichnis"
Response:
{{
  "needs_tools": true,
  "tools": [
    {{"tool_id": "create_directory", "parameters": {{"dirpath": "E:\\\\Building_Agent\\\\Test"}}}}
  ],
  "reasoning": "Need to create directory at specified path"
}}

Example 2 - Create Directory AND File:
User: "Erstelle einen Ordner Test_Phase_2_3 in E:\\Building_Agent und darin eine Datei test.txt mit Inhalt: Phase 2.3 works!"
Response:
{{
  "needs_tools": true,
  "tools": [
    {{"tool_id": "create_directory", "parameters": {{"dirpath": "E:\\\\Building_Agent\\\\Test_Phase_2_3"}}}},
    {{"tool_id": "create_file", "parameters": {{"filepath": "E:\\\\Building_Agent\\\\Test_Phase_2_3\\\\test.txt", "content": "Phase 2.3 works!"}}}}
  ],
  "reasoning": "Need to create directory first, then file with content inside"
}}

Example 3 - Memory Storage:
User: "Mein Name ist Richard"
Response:
{{
  "needs_tools": true,
  "tools": [
    {{"tool_id": "ba_remember", "parameters": {{"content": "User's name is Richard", "tags": ["personal", "identity"]}}}}
  ],
  "reasoning": "Store personal information in memory"
}}

Example 4 - No Tools Needed:
User: "Was ist Python?"
Response:
{{
  "needs_tools": false,
  "tools": [],
  "reasoning": "General knowledge question, no tools required"
}}

Example 5 - Self-Introspection:
User: "Erkläre deine Architektur" or "Was kannst du?" or "Wie funktionierst du?"
Response:
{{
  "needs_tools": true,
  "tools": [
    {{"tool_id": "ba_introspect", "parameters": {{"aspect": "all"}}}}
  ],
  "reasoning": "User asks about my own architecture/capabilities - use introspection tool"
}}

Example 6 - Specific Self-Introspection:
User: "Welche Module hast du?"
Response:
{{
  "needs_tools": true,
  "tools": [
    {{"tool_id": "ba_introspect", "parameters": {{"aspect": "modules"}}}}
  ],
  "reasoning": "User asks specifically about modules"
}}

NOW ANALYZE THE USER REQUEST ABOVE AND RESPOND:
"""
        
        try:
            # Call LLM with enhanced prompt
            response = self._call_ollama_for_json(prompt, model="qwen2.5:7b")
            
            if not response:
                return []
            
            # Parse response
            decision = json.loads(response)
            
            if not decision.get('needs_tools', False):
                return []
            
            tools_to_use = decision.get('tools', [])
            
            if tools_to_use:
                reasoning = decision.get('reasoning', '')
                print(f"[Kontakt v2.1] Tool selection reasoning: {reasoning}")
            
            return tools_to_use
            
        except Exception as e:
            print(f"[Kontakt v2.1] Tool selection LLM failed: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _get_relevant_tool_schemas(self, all_tools: List[Dict], task: str) -> str:
        """
        Get schemas for tools relevant to the task.
        
        Philosophy: Let LLM decide which tools are needed.
        We provide comprehensive tool descriptions, LLM selects.
        No keyword-based filtering - that's the LLM's job!
        """
        schemas = []
        
        # Critical tools with detailed schemas - LLM needs these to make good decisions
        critical_tools = {
            'ba_introspect': {
                'description': 'Introspect BA\'s own architecture, modules, tools, and capabilities. USE THIS when asked about "what are you", "how do you work", "explain your architecture", "your modules", "your capabilities", "deine Architektur", "wie funktionierst du", "was kannst du".',
                'parameters': {
                    'aspect': 'string (optional) - What to introspect: "all" (complete overview), "modules" (architecture), "tools" (available tools), "memory" (memory systems), "pipeline" (processing flow), "capabilities" (what BA can do). Default: "all"'
                }
            },
            'create_directory': {
                'description': 'Create a new directory',
                'parameters': {
                    'dirpath': 'string (required) - Full path to directory to create (e.g., "E:\\\\Building_Agent\\\\Test")'
                }
            },
            'create_file': {
                'description': 'Create a new file with content',
                'parameters': {
                    'filepath': 'string (required) - Full path including filename (e.g., "E:\\\\Building_Agent\\\\test.txt")',
                    'content': 'string (required) - Content to write to file'
                }
            },
            'ba_remember': {
                'description': 'Store information in memory for later recall',
                'parameters': {
                    'content': 'string (required) - What to remember',
                    'tags': 'list (optional) - Category tags like ["personal", "work"]'
                }
            },
            'ba_recall': {
                'description': 'Retrieve information from memory',
                'parameters': {
                    'query': 'string (required) - What to search for'
                }
            },
            'get_system_health': {
                'description': 'Get BA system health status. Use when asked about status, health, or if something is working.',
                'parameters': {}
            },
            'get_errors': {
                'description': 'Get recent errors from BA. Use when debugging or asked about problems.',
                'parameters': {
                    'n': 'integer (optional) - Number of errors to retrieve (default: 3)'
                }
            }
        }
        
        # Add critical tools with full schemas
        for tool_id, schema in critical_tools.items():
            params_text = '\n    '.join([f"- {k}: {v}" for k, v in schema['parameters'].items()]) if schema['parameters'] else '(keine Parameter)'
            schemas.append(f"{tool_id}:\n  Description: {schema['description']}\n  Parameters:\n    {params_text}")
        
        # Add other available tools (simplified) - let LLM see what's available
        # No keyword filtering - LLM decides!
        added_tools = set(critical_tools.keys())
        for tool in all_tools[:30]:  # Show up to 30 tools
            if tool['id'] not in added_tools:
                schemas.append(f"{tool['id']}: {tool['description'][:100]}")
                added_tools.add(tool['id'])
        
        return '\n\n'.join(schemas)
    
    def _call_ollama_for_json(
        self,
        prompt: str,
        model: str = "qwen2.5:7b"
    ) -> Optional[str]:
        """Call Ollama with JSON format enforcement."""
        try:
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "format": "json",
                    "stream": False
                },
                timeout=90  # Increased timeout for complex parameter extraction
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('response', '')
            
            return None
            
        except Exception as e:
            print(f"[Kontakt v2.1] Ollama JSON call failed: {e}")
            return None
    
    def _retrieve_recent_context(self, task: str) -> list:
        """Retrieve recent context from memory."""
        try:
            from ba_memory_v2.tools import memory_search
            
            results = memory_search(
                query=task,
                collection='kontakt_actions',
                limit=5,
                memory_manager=self.memory_manager
            )
            
            if results['success'] and results['count'] > 0:
                print(f"[Kontakt v2.1] Retrieved {results['count']} memories from context")
                return results['results']
            else:
                return []
        
        except Exception as e:
            print(f"[Kontakt v2.1] Memory retrieval failed: {e}")
            return []
    
    def _store_action(self, task: str, result: Dict[str, Any]):
        """Store action in memory."""
        try:
            from ba_memory_v2.tools import memory_store
            from datetime import datetime
            
            content_parts = []
            content_parts.append(f"Task: {task[:200]}")
            content_parts.append(f"Success: {result['success']}")
            
            if result['metadata'].get('tools_used'):
                content_parts.append(f"Tools Used: {result['metadata']['tool_count']}")
            
            content_parts.append(f"Model: {result['metadata'].get('model', 'Unknown')}")
            
            if result['success']:
                response_preview = result['result'][:200]
                content_parts.append(f"Response: {response_preview}...")
            
            content = "\n".join(content_parts)
            
            store_result = memory_store(
                content=content,
                collection='kontakt_actions',
                metadata={
                    'module': 'kontakt_v2',
                    'task': task[:100],
                    'tools_used': result['metadata'].get('tools_used'),
                    'model': result['metadata'].get('model'),
                    'success': result['success'],
                    'timestamp': datetime.now().isoformat()
                },
                memory_manager=self.memory_manager
            )
            
            if store_result['success']:
                print(f"[Kontakt v2.1] ✓ Action stored in memory ({store_result['doc_id'][:8]}...)")
        
        except Exception as e:
            print(f"[Kontakt v2.1] Memory storage failed: {e}")
    
    def _build_messages(
        self,
        task: str,
        context: Dict[str, Any],
        constraints: Optional[Dict[str, Any]],
        tool_results: List[Dict[str, Any]]
    ) -> list:
        """Build message array for LLM."""
        messages = []
        
        # System prompt
        system_prompt = self._build_system_prompt(context, constraints, tool_results)
        messages.append({
            'role': 'system',
            'content': system_prompt
        })
        
        # Chat history
        chat_history = context.get('chat_history', [])
        for msg in chat_history[-10:]:
            if msg.get('role') in ['user', 'assistant']:
                messages.append({
                    'role': msg['role'],
                    'content': msg['content']
                })
        
        # Current task
        messages.append({
            'role': 'user',
            'content': task
        })
        
        return messages
    
    def _build_system_prompt(
        self,
        context: Dict[str, Any],
        constraints: Optional[Dict[str, Any]],
        tool_results: List[Dict[str, Any]]
    ) -> str:
        """Build system prompt with context."""
        parts = []
        
        # USE PASSED SYSTEM PROMPT IF AVAILABLE (from GUI with KB!)
        gui_prompt = context.get('system_prompt', '')
        if gui_prompt:
            parts.append(gui_prompt)
            parts.append("")
        else:
            # Fallback to generic prompt
            parts.append("Du bist der Kontakt-Assistent des Building Agent (BA).")
            parts.append("Du führst natürliche, freundliche Gespräche mit dem User.")
            parts.append("")
        
        # Tool capabilities
        if self.tool_service:
            parts.append("=== DEINE FÄHIGKEITEN ===")
            parts.append("Du hast Zugriff auf verschiedene Tools für:")
            parts.append("- Memory: Informationen speichern und abrufen")
            parts.append("- Filesystem: Dateien und Ordner verwalten")
            parts.append("- Web: Im Internet suchen")
            parts.append("- Und mehr...")
            parts.append("")
            parts.append("WICHTIG: Du nutzt Tools automatisch wenn nötig.")
            parts.append("         Du musst dem User NICHT sagen, dass du")
            parts.append("         'keinen Zugriff' hast - du HAST Zugriff!")
            parts.append("")
        
        # Tool results
        if tool_results:
            parts.append("=== TOOL-ERGEBNISSE ===")
            for i, tr in enumerate(tool_results, 1):
                parts.append(f"\n{i}. Tool: {tr['tool_id']}")
                if tr['success']:
                    parts.append(f"   ✓ Erfolgreich: {tr['result']}")
                else:
                    parts.append(f"   ✗ Fehler: {tr['error']}")
            parts.append("")
            parts.append("WICHTIG: Die Tools wurden bereits ausgeführt!")
            parts.append("         Informiere den User über das Ergebnis.")
            parts.append("         Frage NICHT nochmal nach - es ist bereits erledigt!")
            parts.append("")
        
        # Recent memory
        recent_memory = context.get('recent_memory', [])
        if recent_memory:
            parts.append("=== DEIN GEDÄCHTNIS ===")
            for mem in recent_memory[:3]:
                parts.append(f"- {mem.get('content', 'N/A')[:100]}")
            parts.append("")
        
        # Project context
        briefing = context.get('session_briefing', {})
        if briefing:
            parts.append("=== PROJEKT-KONTEXT ===")
            parts.append(f"Projekt: {briefing.get('project_name', 'Building Agent')}")
            
            components = briefing.get('completed_components', [])
            if components:
                parts.append(f"\nKomponenten ({len(components)}):")
                for comp in components[:5]:
                    parts.append(f"  - {comp}")
            parts.append("")
        
        # Instructions
        parts.append("=== ANWEISUNGEN ===")
        parts.append("- Antworte IMMER auf Deutsch")
        parts.append("- Sei freundlich und hilfsbereit")
        parts.append("- Sei direkt und präzise")
        if tool_results:
            parts.append("- Die Tools wurden BEREITS ausgeführt - frage NICHT nochmal!")
            parts.append("- Informiere den User kurz über das Ergebnis")
        
        return "\n".join(parts)
    
    def _generate_response(self, messages: list) -> str:
        """Generate response via Ollama."""
        response = self._call_ollama(messages, self.model)
        if response:
            self.active_model = self.model
            return response
        
        print(f"[Kontakt v2.1] Primary model failed, trying fallback: {self.fallback_model}")
        response = self._call_ollama(messages, self.fallback_model)
        if response:
            self.active_model = self.fallback_model
            return response
        
        raise Exception("Beide Models nicht verfügbar")
    
    def _call_ollama(self, messages: list, model: str) -> Optional[str]:
        """Call Ollama API."""
        try:
            response = requests.post(
                f"{self.ollama_url}/api/chat",
                json={
                    'model': model,
                    'messages': messages,
                    'stream': True
                },
                stream=True,
                timeout=(30, None)
            )
            
            if response.status_code != 200:
                return None
            
            answer_parts = []
            for line in response.iter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        if 'message' in chunk:
                            content = chunk['message'].get('content', '')
                            if content:
                                answer_parts.append(content)
                        
                        if chunk.get('done', False):
                            break
                    except json.JSONDecodeError:
                        continue
            
            answer = ''.join(answer_parts)
            return answer.strip() if answer else None
            
        except Exception as e:
            print(f"[Kontakt v2.1] Ollama call failed ({model}): {e}")
            return None


# Factory function
def create_kontakt_module(
    model: str = "llama3.1:8b",
    fallback: str = "qwen2.5:7b",
    tool_service: Optional[Any] = None,
    memory_manager: Optional[Any] = None
) -> KontaktModul:
    """
    Create Kontakt module instance (v2.1).
    
    Args:
        model: Primary model
        fallback: Fallback model
        tool_service: Optional ToolService (Phase 2.3)
        memory_manager: Optional MemoryManager
    
    Returns:
        KontaktModul instance
    """
    return KontaktModul(
        model=model,
        fallback_model=fallback,
        tool_service=tool_service,
        memory_manager=memory_manager
    )
