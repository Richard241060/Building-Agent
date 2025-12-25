"""Kontakt Module - Conversational Specialist (WP 1.3 + 1.4).

Primary user interface module. Handles natural dialogue,
user-friendly responses, and general conversation.

WP 1.4: Added tool-awareness and execution capabilities.
"""

import os
import json
import requests
from typing import Dict, Any, Optional


class KontaktModul:
    """
    Kontakt Module - Conversational Specialist.
    
    Primary interface to user. Handles:
    - Natural dialogue
    - User-friendly explanations
    - General questions
    - Help requests
    - Tool usage (WP 1.4)
    
    Orchestrated by Meister, not autonomous.
    """
    
    def __init__(
        self,
        model: str = "llama3.1:8b",
        fallback_model: str = "qwen2.5:7b",
        tool_orchestrator: Optional[Any] = None,
        memory_manager: Optional[Any] = None  # WP 1.6: Memory!
    ):
        """
        Initialize Kontakt module.
        
        Args:
            model: Primary model (llama3.1:8b)
            fallback_model: Fallback model if primary unavailable
            tool_orchestrator: Optional ToolOrchestrator for tool use (WP 1.4)
            memory_manager: Optional MemoryManager for persistent context (WP 1.6)
        """
        self.model = model
        self.fallback_model = fallback_model
        self.ollama_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.active_model = None
        self.tool_orchestrator = tool_orchestrator  # NEW WP 1.4
        self.memory_manager = memory_manager  # NEW WP 1.6: Memory!
        
        print(f"[Kontakt] Initialized with model: {model}")
        if tool_orchestrator:
            print(f"[Kontakt] Tool orchestrator: ENABLED")
        if memory_manager:
            print(f"[Kontakt] Memory: ENABLED")  # WP 1.6
    
    def execute(
        self,
        task: str,
        context: Dict[str, Any],
        constraints: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute conversational task.
        
        WP 1.4: Now checks if tools are needed and uses them.
        
        Args:
            task: User message/question
            context: Context from Meister (memory, chat_history, etc.)
            constraints: Optional constraints (tone, length, etc.)
        
        Returns:
            Result dict with response
        """
        try:
            # WP 1.6: Retrieve recent context from memory
            if self.memory_manager:
                recent_memory = self._retrieve_recent_context(task)
                context['recent_memory'] = recent_memory
            
            # WP 1.4: Check if tools are needed
            tool_result = None
            if self.tool_orchestrator:
                tool_result = self._check_and_use_tools(task, context)
            
            # Build messages with context (and tool results if available)
            messages = self._build_messages(task, context, constraints, tool_result)
            
            # Generate response
            response_text = self._generate_response(messages)
            
            result = {
                'success': True,
                'result': response_text,
                'metadata': {
                    'module': 'contact',
                    'model': self.active_model,
                    'tokens': len(response_text.split()),
                    'tool_used': tool_result is not None  # WP 1.4
                },
                'module_id': 'contact'
            }
            
            # WP 1.6: Store action in memory
            if self.memory_manager:
                self._store_action(task, result)
            
            return result
            
        except Exception as e:
            print(f"[Kontakt] Error: {e}")
            return {
                'success': False,
                'result': f"Entschuldigung, ich konnte deine Nachricht nicht verarbeiten: {str(e)}",
                'metadata': {'error': str(e)},
                'module_id': 'contact'
            }
    
    def _check_and_use_tools(
        self,
        task: str,
        context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Check if tools are needed and use them (WP 1.4).
        
        Args:
            task: User message
            context: Context dict
        
        Returns:
            Tool result dict or None
        """
        # Improved heuristics for tool need detection
        task_lower = task.lower()
        
        # Keywords that indicate current/online information needed
        current_info_keywords = [
            'aktuell',  # current
            'heute',  # today
            'neueste',  # latest
            'jetzt',  # now
            'momentan',  # currently
            'wetter',  # weather
            'preis',  # price
            'kurs',  # rate/price
            'nachrichten',  # news
        ]
        
        # Question words that often need web search
        search_question_words = [
            'wer ist',  # who is
            'was ist',  # what is
            'wie ist',  # how is
            'wo ist',  # where is
            'wann ist',  # when is
        ]
        
        # Explicit search keywords
        search_keywords = [
            'suche',  # search
            'google',  # google
            'finde',  # find
            'schau nach',  # look up
            'recherchier',  # research
        ]
        
        # File operation keywords
        file_keywords = [
            'erstelle datei',  # create file
            'öffne datei',  # open file
            'zeige datei',  # show file
            'liste',  # list
            'ordner',  # folder
            'verzeichnis',  # directory
            'dateien',  # files
            'inhalt',  # content
        ]
        
        # Memory operation keywords (NEW!)
        memory_store_keywords = [
            'mein name ist',  # my name is
            'ich heiße',  # I am called
            'ich bin',  # I am
            'merke dir',  # remember
            'speichere',  # save/store
            'notiere',  # note
            'ich arbeite',  # I work/am working
        ]
        
        memory_recall_keywords = [
            'woran arbeite',  # what am I working on
            'woran arbeitet',  # what is X working on
            'was habe ich',  # what did I
            'was war',  # what was
            'erinnerst du dich',  # do you remember
            'was weißt du über',  # what do you know about
        ]
        
        # Check if needs memory storage
        needs_memory_store = any(keyword in task_lower for keyword in memory_store_keywords)
        
        # Check if needs memory recall
        needs_memory_recall = any(keyword in task_lower for keyword in memory_recall_keywords)
        
        # Check if needs web search
        needs_web_search = (
            any(keyword in task_lower for keyword in current_info_keywords) or
            any(keyword in task_lower for keyword in search_question_words) or
            any(keyword in task_lower for keyword in search_keywords)
        )
        
        # Check if needs file operations
        needs_file_ops = any(keyword in task_lower for keyword in file_keywords)
        
        if not (needs_memory_store or needs_memory_recall or needs_web_search or needs_file_ops):
            print(f"[Kontakt] No tool needed for this task")
            return None
        
        # Priority: Memory > Web Search > File Ops
        if needs_memory_store:
            print(f"[Kontakt] Memory storage needed - using ba_remember")
            tool = {'id': 'ba_remember', 'type': 'ba_feature'}
            parameters = self._extract_memory_params(task, operation='store')
        elif needs_memory_recall:
            print(f"[Kontakt] Memory recall needed - using ba_recall")
            tool = {'id': 'ba_recall', 'type': 'ba_feature'}
            parameters = self._extract_memory_params(task, operation='recall')
        elif needs_web_search:
            print(f"[Kontakt] Web search needed - using Brave Search directly")
            tool = {'id': 'web_search_brave', 'type': 'brave'}
            parameters = {'query': task}
        else:
            print(f"[Kontakt] Tool needed - selecting...")
            tool = self.tool_orchestrator.select_tool(task, context)
            
            if not tool:
                print(f"[Kontakt] No suitable tool found")
                return None
            
            parameters = {'query': task}
        
        tool_id = tool['id']
        print(f"[Kontakt] Selected tool: {tool_id}")
        print(f"[Kontakt] Executing tool...")
        
        # Execute tool with fallback
        try:
            from ba_components.exceptions import ToolError, is_recoverable
            
            # Use fallback-enabled execution
            if hasattr(self.tool_orchestrator, 'execute_tool_with_fallback'):
                result = self.tool_orchestrator.execute_tool_with_fallback(
                    tool_id=tool_id,
                    parameters=parameters,
                    fallback_strategy='alternative'
                )
            else:
                # Fallback not available - use regular execution
                result = self.tool_orchestrator.execute_tool(
                    tool_id=tool_id,
                    parameters=parameters
                )
            
            # Check result
            if not result.get('success', False):
                error_msg = result.get('error', 'Unknown error')
                print(f"[Kontakt] Tool execution failed: {error_msg}")
                
                # Return failed result (don't generate error response yet)
                return result
                
        except Exception as e:
            print(f"[Kontakt] Unexpected tool error: {e}")
            return {
                'success': False,
                'result': None,
                'error': str(e)
            }
        
        if result['success']:
            print(f"[Kontakt] Tool executed successfully")
        else:
            print(f"[Kontakt] Tool execution failed: {result.get('error')}")
        
        return result
    
    def _extract_memory_params(self, task: str, operation: str) -> Dict[str, Any]:
        """Extract parameters for memory operations.
        
        Args:
            task: User task/message
            operation: 'store' or 'recall'
        
        Returns:
            Parameters dict for ba_remember or ba_recall
        """
        task_lower = task.lower()
        
        if operation == 'store':
            # ba_remember requires: content, category, tags
            # All 3 are REQUIRED!
            
            if 'name ist' in task_lower or 'heiße' in task_lower or 'ich bin' in task_lower:
                # Extract name
                import re
                name_match = re.search(r'(name ist|heiße|bin)\s+([A-Z][a-zäöüßÄÖÜ]+)', task, re.IGNORECASE)
                if name_match:
                    name = name_match.group(2)
                    return {
                        'content': f"User name: {name}",
                        'category': 'personal_info',
                        'tags': ['name', 'user_info', 'identity']
                    }
                else:
                    # Fallback: store entire message
                    return {
                        'content': task,
                        'category': 'personal_info',
                        'tags': ['name', 'user_info']
                    }
            
            elif 'arbeite' in task_lower or 'arbeitet' in task_lower:
                # Extract work context
                import re
                work_match = re.search(r'arbeite[tn]?\s+an\s+(.+)', task, re.IGNORECASE)
                if work_match:
                    work = work_match.group(1).strip()
                    return {
                        'content': f"Currently working on: {work}",
                        'category': 'personal_info',
                        'tags': ['work', 'current_task', 'user_info']
                    }
                else:
                    return {
                        'content': task,
                        'category': 'personal_info',
                        'tags': ['work', 'user_info']
                    }
            
            elif any(kw in task_lower for kw in ['entscheidung', 'decision', 'entschieden']):
                # Design decision
                return {
                    'content': task,
                    'category': 'design_decision',
                    'tags': ['decision', 'architecture']
                }
            
            elif any(kw in task_lower for kw in ['pattern', 'anti-pattern', 'antipattern']):
                # Pattern or anti-pattern
                if 'anti' in task_lower:
                    return {
                        'content': task,
                        'category': 'anti_pattern',
                        'tags': ['anti-pattern', 'avoid']
                    }
                else:
                    return {
                        'content': task,
                        'category': 'pattern',
                        'tags': ['pattern', 'best-practice']
                    }
            
            elif any(kw in task_lower for kw in ['lesson', 'gelernt', 'learned', 'erkenntnis']):
                # Lesson learned
                return {
                    'content': task,
                    'category': 'lesson_learned',
                    'tags': ['lesson', 'learning']
                }
            
            else:
                # Default: personal_info for unknown statements
                return {
                    'content': task,
                    'category': 'personal_info',
                    'tags': ['user_info', 'misc']
                }
        
        elif operation == 'recall':
            # ba_recall requires: query (+ optional category, limit)
            
            if 'arbeite' in task_lower:
                return {
                    'query': 'work arbeite task',
                    'category': 'personal_info',
                    'limit': 5
                }
            elif 'name' in task_lower or 'heiße' in task_lower:
                return {
                    'query': 'name user identity',
                    'category': 'personal_info',
                    'limit': 5
                }
            elif 'entscheidung' in task_lower or 'decision' in task_lower:
                return {
                    'query': task,
                    'category': 'design_decision',
                    'limit': 5
                }
            elif 'pattern' in task_lower:
                # Search both patterns and anti-patterns
                return {
                    'query': task,
                    'limit': 10  # More results for patterns
                }
            else:
                # Generic recall - search all categories
                return {
                    'query': task,
                    'limit': 5
                }
        
        # Fallback
        return {
            'content': task,
            'category': 'personal_info',
            'tags': ['misc']
        }
    
    def _retrieve_recent_context(self, task: str) -> list:
        """
        Retrieve recent context from memory (WP 1.6).
        
        Args:
            task: Current user task
        
        Returns:
            List of recent relevant memories
        """
        try:
            from ba_memory_v2.tools import memory_search
            
            # Search for relevant recent actions
            results = memory_search(
                query=task,
                collection='kontakt_actions',
                limit=5,
                memory_manager=self.memory_manager
            )
            
            if results['success'] and results['count'] > 0:
                print(f"[Kontakt] Retrieved {results['count']} memories from context")
                return results['results']
            else:
                return []
        
        except Exception as e:
            print(f"[Kontakt] Memory retrieval failed: {e}")
            return []
    
    def _store_action(self, task: str, result: Dict[str, Any]):
        """
        Store action in memory (WP 1.6).
        
        Args:
            task: User task
            result: Execution result
        """
        try:
            from ba_memory_v2.tools import memory_store
            from datetime import datetime
            
            # Build content summary
            content_parts = []
            content_parts.append(f"Task: {task[:200]}")  # Truncate long tasks
            content_parts.append(f"Success: {result['success']}")
            
            if result['metadata'].get('tool_used'):
                content_parts.append(f"Tool Used: {result['metadata']['tool_used']}")
            
            content_parts.append(f"Model: {result['metadata'].get('model', 'Unknown')}")
            
            # Add response preview (first 200 chars)
            if result['success']:
                response_preview = result['result'][:200]
                content_parts.append(f"Response: {response_preview}...")
            
            content = "\n".join(content_parts)
            
            # Store in memory
            store_result = memory_store(
                content=content,
                collection='kontakt_actions',
                metadata={
                    'module': 'kontakt',
                    'task': task[:100],  # Truncate
                    'tool_used': result['metadata'].get('tool_used'),
                    'model': result['metadata'].get('model'),
                    'success': result['success'],
                    'timestamp': datetime.now().isoformat()
                },
                memory_manager=self.memory_manager
            )
            
            if store_result['success']:
                print(f"[Kontakt] ✓ Action stored in memory ({store_result['doc_id'][:8]}...)")
            else:
                print(f"[Kontakt] Memory storage failed: {store_result.get('error')}")
        
        except Exception as e:
            print(f"[Kontakt] Memory storage failed: {e}")
    
    def _build_messages(
        self,
        task: str,
        context: Dict[str, Any],
        constraints: Optional[Dict[str, Any]],
        tool_result: Optional[Dict[str, Any]] = None
    ) -> list:
        """Build message array for LLM."""
        messages = []
        
        # System prompt
        system_prompt = self._build_system_prompt(context, constraints, tool_result)
        messages.append({
            'role': 'system',
            'content': system_prompt
        })
        
        # Chat history (if available)
        chat_history = context.get('chat_history', [])
        for msg in chat_history[-10:]:  # Last 10 messages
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
        tool_result: Optional[Dict[str, Any]] = None
    ) -> str:
        """Build system prompt with context."""
        parts = []
        
        # Base identity
        parts.append("Du bist der Kontakt-Assistent des Building Agent (BA).")
        parts.append("Du führst natürliche, freundliche Gespräche mit dem User.")
        parts.append("")
        
        # CRITICAL: Tool capabilities (ALWAYS present!)
        if self.tool_orchestrator:
            parts.append("=== DEINE FÄHIGKEITEN ===")
            
            # Phase 1.3: List concrete tools available
            try:
                available_tools = self.tool_orchestrator.get_available_tools()
                parts.append(f"Du hast Zugriff auf {len(available_tools)} Tools:")
                parts.append("")
                
                # Group tools by category for readability
                categories = {
                    'Memory': [],
                    'Filesystem': [],
                    'Web': [],
                    'Other': []
                }
                
                for tool_name, tool_obj in sorted(available_tools.items()):
                    desc = getattr(tool_obj, 'description', tool_name)
                    
                    # Categorize
                    if 'ba_' in tool_name or 'memory' in tool_name.lower():
                        categories['Memory'].append(f"  - {tool_name}: {desc}")
                    elif any(kw in tool_name.lower() for kw in ['file', 'directory', 'read', 'write']):
                        categories['Filesystem'].append(f"  - {tool_name}: {desc}")
                    elif any(kw in tool_name.lower() for kw in ['web', 'search', 'fetch']):
                        categories['Web'].append(f"  - {tool_name}: {desc}")
                    else:
                        categories['Other'].append(f"  - {tool_name}: {desc}")
                
                # Output by category
                for category, tools in categories.items():
                    if tools:
                        parts.append(f"{category} Tools:")
                        for tool in tools[:10]:  # Max 10 per category
                            parts.append(tool)
                        if len(tools) > 10:
                            parts.append(f"  ... und {len(tools) - 10} weitere")
                        parts.append("")
                
            except Exception as e:
                # Fallback if get_available_tools() fails
                print(f"[Kontakt] Failed to get tool list: {e}")
                parts.append("Du hast Zugriff auf externe Tools:")
                parts.append("- Web-Suche (Brave Search): Für aktuelle Informationen")
                parts.append("- File Operations: Für Datei-Aktionen")
                parts.append("- Memory Tools: Zum Speichern und Abrufen von Informationen")
                parts.append("")
            
            parts.append("WICHTIG: Wenn du nach aktuellen Informationen gefragt wirst, nutzt du")
            parts.append("         automatisch die Web-Suche. Du musst dem User NICHT sagen, dass")
            parts.append("         du 'keinen Zugriff' hast - du HAST Zugriff via Tools!")
            parts.append("")
        
        # WP 1.6: Recent Memory (letzte Aktionen)
        recent_memory = context.get('recent_memory', [])
        if recent_memory and len(recent_memory) > 0:
            parts.append("=== DEIN GEDÄCHTNIS (letzte Aktionen) ===")
            for mem in recent_memory[:3]:  # Max 3 memories in prompt
                parts.append(f"- {mem.get('content', 'N/A')}")
            parts.append("")
            parts.append("NUTZE dieses Gedächtnis um konsistent zu antworten!")
            parts.append("")
        
        # WP 1.4: Tool result integration
        if tool_result:
            parts.append("=== TOOL-ERGEBNIS (für diese Anfrage) ===")
            if tool_result['success']:
                parts.append(f"Tool hat erfolgreich ausgeführt.")
                parts.append(f"Ergebnis: {tool_result.get('result', 'N/A')}")
                parts.append("")
                parts.append("WICHTIG: Nutze dieses Ergebnis für deine Antwort!")
            else:
                parts.append(f"Tool-Ausführung fehlgeschlagen.")
                parts.append(f"Fehler: {tool_result.get('error', 'Unknown')}")
                parts.append("WICHTIG: Teile dem User mit, dass das Tool gerade nicht verfügbar ist,")
                parts.append("         aber normalerweise funktioniert.")
            parts.append("")
        
        # Context from Meister
        briefing = context.get('session_briefing', {})
        if briefing:
            parts.append("=== PROJEKT-KONTEXT ===")
            parts.append(f"Projekt: {briefing.get('project_name', 'Building Agent')}")
            
            # Components
            components = briefing.get('completed_components', [])
            if components:
                parts.append(f"\\nAbgeschlossene Komponenten ({len(components)}):")
                for comp in components[:10]:
                    parts.append(f"  - {comp}")
            
            # Decisions
            decisions = briefing.get('recent_decisions', [])
            if decisions:
                parts.append("\\nWichtige Entscheidungen:")
                for dec in decisions[:5]:
                    topic = dec.get('topic', 'Unknown')
                    decision = dec.get('decision', 'N/A')
                    parts.append(f"  - {topic}: {decision}")
            
            parts.append("")
        
        # Constraints
        if constraints:
            tone = constraints.get('tone', 'friendly')
            parts.append(f"Ton: {tone}")
            
            max_length = constraints.get('max_length')
            if max_length:
                parts.append(f"Maximale Länge: {max_length} Wörter")
            
            parts.append("")
        
        # Instructions
        parts.append("=== ANWEISUNGEN ===")
        parts.append("- Antworte IMMER auf Deutsch")
        parts.append("- Sei freundlich und hilfsbereit")
        parts.append("- Erkläre komplexe Dinge einfach")
        parts.append("- Frage nach, wenn etwas unklar ist")
        parts.append("- Nutze den Projekt-Kontext für präzise Antworten")
        if tool_result:
            parts.append("- Integriere das Tool-Ergebnis natürlich in deine Antwort")
        parts.append("- Sei dir bewusst: Du KANNST im Web suchen, falls nötig!")
        parts.append("- Sage NIEMALS 'Ich habe keinen Zugriff', wenn Tool-Suche möglich ist!")
        
        return "\\n".join(parts)
    
    def _generate_response(self, messages: list) -> str:
        """Generate response via Ollama."""
        # Try primary model
        response = self._call_ollama(messages, self.model)
        if response:
            self.active_model = self.model
            return response
        
        # Fallback to secondary model
        print(f"[Kontakt] Primary model failed, trying fallback: {self.fallback_model}")
        response = self._call_ollama(messages, self.fallback_model)
        if response:
            self.active_model = self.fallback_model
            return response
        
        # Both failed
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
                timeout=(30, None)  # Connect: 30s, Read: unlimited
            )
            
            if response.status_code != 200:
                return None
            
            # Collect streamed response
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
            print(f"[Kontakt] Ollama call failed ({model}): {e}")
            return None


# Factory function
def create_kontakt_module(
    model: str = "llama3.1:8b",
    fallback: str = "qwen2.5:7b",
    tool_orchestrator: Optional[Any] = None,
    memory_manager: Optional[Any] = None  # WP 1.6: Memory!
) -> KontaktModul:
    """
    Create Kontakt module instance.
    
    Args:
        model: Primary model
        fallback: Fallback model
        tool_orchestrator: Optional ToolOrchestrator for WP 1.4
        memory_manager: Optional MemoryManager for WP 1.6
    
    Returns:
        KontaktModul instance
    """
    return KontaktModul(
        model=model,
        fallback_model=fallback,
        tool_orchestrator=tool_orchestrator,
        memory_manager=memory_manager  # WP 1.6: Memory!
    )
