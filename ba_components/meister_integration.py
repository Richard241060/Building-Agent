"""
Meister-Bridge - Verbindet Building Agent mit Meister POC

Diese Bridge ermöglicht:
- Session-Briefings für Claude beim BA-Start
- Governance-Checks vor Tool-AI Aufrufen
- Direkte Befragung des Meisters
- Recording von Build-Ergebnissen

Design: Fail-Safe - BA läuft auch wenn Meister offline ist
"""

import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass

# Add Meister POC to Python path
MEISTER_POC_PATH = Path(r"E:\Building_Agent\features\meister_poc\src")
sys.path.insert(0, str(MEISTER_POC_PATH))

# Import Meister components (with error handling)
try:
    from core.meister import Meister
    from core.governance import GovernanceDecision
    from core.context import ProjectContext
    MEISTER_AVAILABLE = True
except ImportError as e:
    print(f"[WARNING] Meister POC import failed: {e}")
    print(f"[WARNING] Expected location: {MEISTER_POC_PATH}")
    MEISTER_AVAILABLE = False
    Meister = None
    GovernanceDecision = None
    ProjectContext = None


@dataclass
class RoutingDecision:
    """
    Result of Meister's routing analysis.
    
    Represents the decision about how to handle a user request:
    - ANSWER_LOCALLY: Meister answers with Groq + project context (90%)
    - DELEGATE_CLAUDE_TOOLS: Claude with file/web tools (5%)
    - DELEGATE_ORCHESTRATOR: Complex reasoning via Orchestrator (5%)
    """
    action: str  # ANSWER_LOCALLY, DELEGATE_CLAUDE_TOOLS, DELEGATE_ORCHESTRATOR
    confidence: float  # 0.0-1.0
    reason: str  # Human-readable explanation
    context_needed: bool  # Whether to inject project context
    estimated_cost: float  # Estimated API cost in USD


class MeisterBridge:
    """
    Bridge between Building Agent and Meister POC.
    
    Provides minimal API for:
    - Session briefings (project context for Claude)
    - Governance checks (request validation)
    - Question answering (direct Meister queries)
    - Build result recording (learning from outcomes)
    
    All methods are fail-safe - returns sensible defaults on error.
    """
    
    def __init__(self):
        """
        Initialize Meister Bridge.
        
        Attempts to connect to Meister POC. If connection fails,
        bridge operates in degraded mode (all checks pass, no memory).
        """
        self.connected = False
        self.meister = None
        self.connection_error = None
        
        if not MEISTER_AVAILABLE:
            self.connection_error = "Meister POC imports not available"
            print("[WARNING] Meister-Bridge: Imports nicht verfügbar (degraded mode)")
            return
        
        try:
            # Initialize Meister POC
            self.meister = Meister()
            self.connected = True
            print("[OK] Meister-Bridge verbunden")
            print(f"     POC-Location: {MEISTER_POC_PATH}")
            
        except Exception as e:
            self.connection_error = str(e)
            print(f"[ERROR] Meister-Bridge Verbindung fehlgeschlagen: {e}")
            print("[WARNING] Läuft im degraded mode (ohne Meister)")
    
    def get_session_briefing(self) -> Dict[str, Any]:
        """
        Hole Projekt-Kontext vom Meister für Claude beim BA-Start.
        
        Returns strukturiertes Dict mit:
        - project_name: Name des Projekts
        - architecture: Architektur-Info (dict)
        - completed_components: Liste abgeschlossener Components
        - recent_decisions: Top 5 Architekturentscheidungen
        - established_patterns: Etablierte Patterns/Best Practices
        - open_tasks: Top 3 offene Tasks mit Priorität
        - lessons_learned: Top 3 Lessons Learned
        
        Returns:
            Dict mit Projektkontext (leer wenn Meister offline oder Daten unvollständig)
        """
        if not self.connected:
            return {
                "error": f"Meister nicht verbunden: {self.connection_error}",
                "project_name": "Building Agent (offline)",
                "completed_components": [],
                "recent_decisions": [],
                "established_patterns": [],
                "open_tasks": [],
                "lessons_learned": []
            }
        
        try:
            # Get ProjectContext from Meister
            # CRITICAL: Use topic=None to get ALL components (not filtered)
            context: ProjectContext = self.meister.memory.get_context(topic=None)
            
            # CRITICAL FIX: Map ProjectContext attributes correctly
            # context.components is a List[Component], we need to extract names
            completed_components = [
                comp.name for comp in context.components
            ] if context.components else []
            
            # Format for Claude - robust gegen fehlende Attribute
            briefing = {
                "project_name": getattr(context, 'project_name', 'Building Agent'),
                "architecture": getattr(context, 'architecture', {}),
                "completed_components": completed_components,
                "recent_decisions": self._format_decisions(
                    getattr(context, 'recent_decisions', [])
                ),
                "established_patterns": getattr(context, 'patterns', []),
                "open_tasks": self._format_tasks(
                    getattr(context, 'open_tasks', [])
                ),
                "lessons_learned": getattr(context, 'lessons_learned', [])
            }
            
            return briefing
            
        except Exception as e:
            print(f"[ERROR] get_session_briefing failed: {e}")
            return {
                "error": str(e),
                "project_name": "Building Agent (Fehler beim Laden)",
                "completed_components": [],
                "recent_decisions": [],
                "established_patterns": [],
                "open_tasks": [],
                "lessons_learned": []
            }
    
    def check_request(self, request: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Governance-Check vor Tool-AI Aufruf.
        
        Prüft Request gegen Constitutional Rules und gibt Entscheidung zurück.
        Bei Fehler oder Meister offline: ALLOW (Fail-Safe).
        
        Args:
            request: User-Anfrage oder Tool-Request
            context: Zusätzlicher Kontext (optional)
        
        Returns:
            Dict mit:
            - allowed: bool (True = OK, False = Block)
            - action: str ("ALLOW", "BLOCK", "WARN", "REVIEW")
            - reason: str (Begründung)
            - rule_id: str | None (ID der geprüften Regel)
            - confidence: float (Confidence-Score 0.0-1.0)
            - matched_patterns: List[str] (Gematchte Patterns)
        """
        if not self.connected:
            # Fail-Safe: Erlaube bei Offline-Meister
            return {
                "allowed": True,
                "action": "ALLOW",
                "reason": "Meister offline (Fallback: ALLOW)",
                "rule_id": None,
                "confidence": 1.0,
                "matched_patterns": []
            }
        
        try:
            # Add BA context
            ba_context = context or {}
            ba_context["application"] = "building_agent"
            ba_context["timestamp"] = datetime.now().isoformat()
            
            # Governance-Check via Meister
            decision: GovernanceDecision = self.meister.check_request(
                request=request,
                context=ba_context
            )
            
            # Format result
            return {
                "allowed": decision.is_allowed(),
                "action": decision.action.value if decision.action else "ALLOW",
                "reason": decision.reason or "No specific reason",
                "rule_id": decision.rule_id,
                "confidence": decision.confidence,
                "matched_patterns": decision.matched_patterns or []
            }
            
        except Exception as e:
            print(f"[ERROR] check_request failed: {e}")
            # Fail-Safe: Erlaube bei Fehler
            return {
                "allowed": True,
                "action": "ALLOW",
                "reason": f"Check-Fehler (Fallback: ALLOW): {e}",
                "rule_id": None,
                "confidence": 0.0,
                "matched_patterns": []
            }
    
    def ask_question(self, question: str) -> str:
        """
        Frage den Meister direkt (für @meister Commands).
        
        IMPROVED: Uses Groq API with full context instead of simple pattern matching.
        Falls back to basic memory.ask() if Groq unavailable.
        
        Ermöglicht direkte Befragung des Meister-Memory durch:
        - Richard via GUI (@meister ask ...)
        - Claude via programmatischen Aufruf
        
        Args:
            question: Frage an den Meister
        
        Returns:
            Antwort vom Meister (str)
        """
        if not self.connected:
            return f"Meister nicht verbunden: {self.connection_error}"
        
        try:
            # Try intelligent answering with Groq API (fast + smart)
            answer = self._ask_with_groq(question)
            if answer:
                return answer
            
            # Fallback to basic pattern matching
            print("[INFO] Groq unavailable, using fallback pattern matching")
            answer = self.meister.memory.ask(question)
            return answer
            
        except Exception as e:
            return f"Fehler beim Befragen des Meisters: {e}"
    
    def _ask_with_groq(self, question: str) -> Optional[str]:
        """
        Answer question using Groq API with full project context.
        
        Args:
            question: User question
        
        Returns:
            Answer from Groq, or None if Groq unavailable
        """
        try:
            import os
            import requests
            
            # Get Groq API key
            groq_api_key = os.getenv('GROQ_API_KEY')
            if not groq_api_key:
                return None
            
            # Build rich context from session briefing
            briefing = self.session_briefing if hasattr(self, 'session_briefing') else self.get_session_briefing()
            
            context_parts = []
            context_parts.append("PROJECT CONTEXT:")
            context_parts.append(f"Project: {briefing.get('project_name', 'Unknown')}")
            context_parts.append("")
            
            # Architecture
            arch = briefing.get('architecture', {})
            if arch:
                context_parts.append("Architecture:")
                for key, value in arch.items():
                    context_parts.append(f"  - {key}: {value}")
                context_parts.append("")
            
            # Components
            components = briefing.get('completed_components', [])
            if components:
                context_parts.append(f"Completed Components ({len(components)}):")
                for comp in components:
                    context_parts.append(f"  - {comp}")
                context_parts.append("")
            
            # Decisions
            decisions = briefing.get('recent_decisions', [])
            if decisions:
                context_parts.append("Architecture Decisions:")
                for dec in decisions:
                    topic = dec.get('topic', 'Unknown')
                    decision = dec.get('decision', 'N/A')
                    reasoning = dec.get('reasoning', '')
                    context_parts.append(f"  - {topic}: {decision}")
                    if reasoning:
                        context_parts.append(f"    Reasoning: {reasoning}")
                context_parts.append("")
            
            # Patterns
            patterns = briefing.get('established_patterns', [])
            if patterns:
                context_parts.append("Established Patterns:")
                for pattern in patterns[:5]:  # Top 5
                    context_parts.append(f"  - {pattern}")
                context_parts.append("")
            
            # Lessons
            lessons = briefing.get('lessons_learned', [])
            if lessons:
                context_parts.append("Lessons Learned:")
                for lesson in lessons[:5]:  # Top 5
                    context_parts.append(f"  - {lesson}")
                context_parts.append("")
            
            context = "\n".join(context_parts)
            
            # Call Groq API
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {groq_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama-3.3-70b-versatile",  # Fast + Smart
                    "messages": [
                        {
                            "role": "system",
                            "content": f"""You are the Meister (project knowledge assistant) for the Building Agent development project.

Your role: Answer questions about the project based on the provided context.

Guidelines:
- Answer in German if the question is in German, otherwise English
- Be concise and specific
- Reference concrete decisions, components, or patterns when relevant
- If the answer is not in the context, say so honestly

{context}"""
                        },
                        {
                            "role": "user",
                            "content": question
                        }
                    ],
                    "temperature": 0.3,  # Low temp for factual answers
                    "max_tokens": 500
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                answer = data['choices'][0]['message']['content']
                return answer.strip()
            else:
                print(f"[WARNING] Groq API error: {response.status_code}")
                return None
                
        except ImportError:
            return None  # requests not available
        except Exception as e:
            print(f"[WARNING] Groq API call failed: {e}")
            return None
    
    def route_request(
        self, 
        message: str, 
        chat_history: List[Dict[str, str]]
    ) -> RoutingDecision:
        """
        Analyze user request and decide how to handle it.
        
        This is the CORE orchestration logic. Meister examines the request
        and decides:
        - Can I answer this locally with my project knowledge?
        - Does this need file operations? → Claude
        - Does this need web search? → Claude
        - Is this complex reasoning? → Orchestrator
        
        Args:
            message: User's message
            chat_history: Previous conversation context
        
        Returns:
            RoutingDecision with action and reasoning
        """
        
        if not self.connected:
            # Fallback to Claude if Meister offline
            return RoutingDecision(
                action="DELEGATE_CLAUDE_TOOLS",
                confidence=1.0,
                reason="Meister offline - using Claude fallback",
                context_needed=False,
                estimated_cost=0.01
            )
        
        message_lower = message.lower().strip()
        
        # RULE 1: Trivial greetings → Local (no AI needed)
        trivial_greetings = ['hi', 'hello', 'hallo', 'hey', 'thanks', 'danke', 'ok']
        if message_lower in trivial_greetings:
            return RoutingDecision(
                action="ANSWER_LOCALLY",
                confidence=1.0,
                reason="Trivial greeting - no AI needed",
                context_needed=False,
                estimated_cost=0.0
            )
        
        # RULE 2: File operations → Claude (has file tools)
        file_keywords = [
            'create file', 'write file', 'edit file', 'read file',
            'list directory', 'delete file', 'move file', 'copy file',
            'fix bug in', 'change', 'modify', 'update file'
        ]
        if any(kw in message_lower for kw in file_keywords):
            return RoutingDecision(
                action="DELEGATE_CLAUDE_TOOLS",
                confidence=0.95,
                reason="File operations detected - needs file system tools",
                context_needed=True,
                estimated_cost=0.01
            )
        
        # RULE 3: Web search → Claude (has web tools)
        web_keywords = [
            'search', 'google', 'find online', 'fetch url', 'web search',
            'http://', 'https://', 'www.', '.com', '.de', '.org'
        ]
        if any(kw in message_lower for kw in web_keywords):
            return RoutingDecision(
                action="DELEGATE_CLAUDE_TOOLS",
                confidence=0.95,
                reason="Web search/fetch detected - needs web tools",
                context_needed=False,
                estimated_cost=0.005
            )
        
        # RULE 4: Project knowledge questions → Local (Groq + Context)
        knowledge_keywords = [
            'architecture', 'decision', 'component', 'pattern', 'lesson',
            'why', 'what is', 'which', 'how', 'explain',
            'routing strategy', 'orchestr', 'design', 'principle'
        ]
        if any(kw in message_lower for kw in knowledge_keywords):
            return RoutingDecision(
                action="ANSWER_LOCALLY",
                confidence=0.9,
                reason="Project knowledge question - answering with Groq + context",
                context_needed=True,
                estimated_cost=0.0001
            )
        
        # RULE 5: Build/Create requests → Claude (complex + file ops)
        build_keywords = [
            'build', 'create', 'implement', 'develop', 'code',
            'feature', 'component', 'system', 'module'
        ]
        if any(kw in message_lower for kw in build_keywords):
            return RoutingDecision(
                action="DELEGATE_CLAUDE_TOOLS",
                confidence=0.85,
                reason="Build/create request - needs tools + complex reasoning",
                context_needed=True,
                estimated_cost=0.02
            )
        
        # RULE 6: Complex reasoning (long prompts) → Orchestrator
        if len(message) > 500:
            return RoutingDecision(
                action="DELEGATE_ORCHESTRATOR",
                confidence=0.8,
                reason="Long/complex prompt - using Orchestrator for intelligent routing",
                context_needed=True,
                estimated_cost=0.005
            )
        
        # DEFAULT: Try local first (conservative)
        return RoutingDecision(
            action="ANSWER_LOCALLY",
            confidence=0.7,
            reason="General question - attempting local answer with Groq",
            context_needed=True,
            estimated_cost=0.0001
        )
    
    def answer_with_context(
        self,
        message: str,
        chat_history: List[Dict[str, str]]
    ) -> str:
        """
        Answer user request locally using Groq + project context.
        
        This is the LOCAL PATH (90% of requests).
        - Builds rich context from session_briefing
        - Calls Groq API (llama-3.3-70b) with full project knowledge
        - Returns intelligent, context-aware answer
        
        Args:
            message: User's question
            chat_history: Conversation history for context
        
        Returns:
            Answer as string
        """
        
        if not self.connected:
            return "Meister nicht verfügbar. Bitte versuche es später erneut."
        
        try:
            import os
            import requests
            
            # Get Groq API key
            groq_api_key = os.getenv('GROQ_API_KEY')
            if not groq_api_key:
                return "Groq API nicht verfügbar. Bitte versuche @meister ask <frage>"
            
            # Build rich context from session briefing
            briefing = self.session_briefing if hasattr(self, 'session_briefing') else self.get_session_briefing()
            
            # Format context for LLM
            context_parts = []
            context_parts.append("=== PROJECT KNOWLEDGE ===")
            context_parts.append(f"Project: {briefing.get('project_name', 'Building Agent')}")
            context_parts.append("")
            
            # Architecture
            arch = briefing.get('architecture', {})
            if arch:
                context_parts.append("Architecture:")
                for key, value in arch.items():
                    context_parts.append(f"  {key}: {value}")
                context_parts.append("")
            
            # Components
            components = briefing.get('completed_components', [])
            if components:
                context_parts.append(f"Completed Components ({len(components)}):")
                for comp in components:
                    context_parts.append(f"  - {comp}")
                context_parts.append("")
            
            # Decisions
            decisions = briefing.get('recent_decisions', [])
            if decisions:
                context_parts.append("Recent Architecture Decisions:")
                for dec in decisions[:5]:  # Top 5
                    topic = dec.get('topic', 'Unknown')
                    decision = dec.get('decision', 'N/A')
                    reasoning = dec.get('reasoning', '')
                    context_parts.append(f"  • {topic}")
                    context_parts.append(f"    Decision: {decision}")
                    if reasoning:
                        context_parts.append(f"    Reasoning: {reasoning}")
                context_parts.append("")
            
            # Patterns
            patterns = briefing.get('established_patterns', [])
            if patterns:
                context_parts.append("Established Patterns:")
                for pattern in patterns[:7]:
                    context_parts.append(f"  - {pattern}")
                context_parts.append("")
            
            # Lessons
            lessons = briefing.get('lessons_learned', [])
            if lessons:
                context_parts.append("Lessons Learned:")
                for lesson in lessons[:5]:
                    context_parts.append(f"  - {lesson}")
                context_parts.append("")
            
            context = "\n".join(context_parts)
            
            # Build conversation history for Groq (last 10 messages for context)
            groq_messages = []
            
            # System prompt with project context
            groq_messages.append({
                "role": "system",
                "content": f"""You are BA (Building Agent), an AI assistant with deep knowledge of the Building Agent project.

{context}

Guidelines:
- Answer questions based on the project knowledge above
- Be concise and specific
- Reference concrete decisions, components, or patterns when relevant
- Answer in German if the question is in German, otherwise English
- If you don't know something, say so honestly
- You are the FIRST contact point - answer directly, don't suggest using other tools"""
            })
            
            # Add recent chat history for context (last 10 messages)
            recent_history = chat_history[-10:] if len(chat_history) > 10 else chat_history
            for msg in recent_history:
                if msg.get('role') in ['user', 'assistant']:
                    groq_messages.append({
                        "role": msg['role'],
                        "content": msg['content']
                    })
            
            # Add current user message
            groq_messages.append({
                "role": "user",
                "content": message
            })
            
            # Call Groq API
            print(f"[Meister] Answering locally with Groq + context...")
            
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {groq_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": groq_messages,
                    "temperature": 0.5,  # Balanced between factual and natural
                    "max_tokens": 1000,
                    "top_p": 1,
                    "stream": False
                },
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                answer = data['choices'][0]['message']['content']
                
                # Log success
                print(f"[Meister] ✅ Answered locally (cost: ~$0.0001)")
                
                return answer.strip()
            else:
                print(f"[WARNING] Groq API error: {response.status_code}")
                # Fallback to basic Meister memory
                return self.meister.memory.ask(message)
        
        except Exception as e:
            print(f"[ERROR] answer_with_context failed: {e}")
            # Fallback to basic Meister memory
            try:
                return self.meister.memory.ask(message)
            except:
                return f"Fehler beim Beantworten: {e}"
    
    def process_query(self, message: str, context: Dict[str, Any]) -> str:
        """
        Main entry point for processing user queries through MeisterBridge.
        
        This method orchestrates the entire query handling:
        1. Routes query through route_request()
        2. Handles locally or delegates to appropriate system
        3. Returns response string
        
        Args:
            message: User's message/query
            context: Context dict containing:
                - chat_history: List[Dict] - previous messages
                - current_model: str - current model name
        
        Returns:
            Response string
        """
        # Get chat history from context
        chat_history = context.get('chat_history', [])
        
        # Route the request
        decision = self.route_request(message, chat_history)
        
        print(f"[MeisterBridge] Route decision: {decision.action} (confidence: {decision.confidence:.2f})")
        print(f"[MeisterBridge] Reason: {decision.reason}")
        
        # Handle based on routing decision
        if decision.action == "ANSWER_LOCALLY":
            # Answer locally with Groq + project context
            return self.answer_with_context(message, chat_history)
        
        elif decision.action == "DELEGATE_CLAUDE_TOOLS":
            # TODO: Delegate to Claude API with tools
            # For now, return instruction to use tools
            return f"Diese Anfrage benötigt Tool-Zugriff. Bitte verwende den Claude API Modus.\n\nGrund: {decision.reason}"
        
        elif decision.action == "DELEGATE_ORCHESTRATOR":
            # TODO: Delegate to Orchestrator
            # For now, return instruction to use orchestrator
            return f"Diese Anfrage benötigt den Orchestrator.\n\nGrund: {decision.reason}"
        
        else:
            # Unknown action - fallback to local
            return self.answer_with_context(message, chat_history)
    
    def record_build_result(
        self,
        feature_name: str,
        success: bool,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Speichere Build-Ergebnis im Meister-Memory.
        
        Ermöglicht dem Meister aus erfolgreichen und fehlgeschlagenen
        Builds zu lernen.
        
        Args:
            feature_name: Name des gebauten Features
            success: Build erfolgreich? (True/False)
            details: Zusätzliche Details:
                - version: str
                - lessons: List[str]
                - patterns: List[str]
                - error: str (bei Fehler)
        """
        if not self.connected:
            print(f"[WARNING] record_build_result: Meister offline (nicht gespeichert)")
            return
        
        try:
            details = details or {}
            
            # Event für Success
            if success:
                event = {
                    "type": "component_completed",
                    "name": feature_name,
                    "version": details.get("version", "1.0"),
                    "status": "completed",
                    "interfaces": details.get("interfaces", []),
                    "file_path": details.get("file_path"),
                    "created_at": datetime.now().isoformat()
                }
                self.meister.memory.record(event)
                
                # Record Patterns wenn vorhanden
                if "patterns" in details:
                    for pattern in details["patterns"]:
                        self.meister.memory.record({
                            "type": "pattern_established",
                            "pattern": pattern
                        })
                
                # Record Lessons wenn vorhanden
                if "lessons" in details:
                    for lesson in details["lessons"]:
                        self.meister.memory.record({
                            "type": "lesson_learned",
                            "lesson": lesson
                        })
            
            # Event für Failure
            else:
                event = {
                    "type": "build_failed",
                    "name": feature_name,
                    "error": details.get("error", "Unknown error"),
                    "timestamp": datetime.now().isoformat()
                }
                self.meister.memory.record(event)
            
            print(f"[Meister] Build-Ergebnis gespeichert: {feature_name} ({'✅' if success else '❌'})")
            
        except Exception as e:
            print(f"[ERROR] record_build_result failed: {e}")
            # Nicht kritisch - BA läuft weiter
    
    # Helper Methods
    
    def _format_decisions(self, decisions: List[Any]) -> List[Dict[str, str]]:
        """Format decisions for briefing (robust gegen verschiedene Formate)."""
        formatted = []
        for d in decisions:
            if isinstance(d, dict):
                formatted.append({
                    "topic": d.get("topic", "Unknown"),
                    "decision": d.get("decision", "N/A"),
                    "decided_at": d.get("decided_at", "")
                })
            else:
                # Fallback für andere Typen
                formatted.append({
                    "topic": str(d),
                    "decision": "",
                    "decided_at": ""
                })
        return formatted
    
    def _format_tasks(self, tasks: List[Any]) -> List[Dict[str, str]]:
        """Format tasks for briefing (robust gegen verschiedene Formate)."""
        formatted = []
        for t in tasks:
            if hasattr(t, 'title') and hasattr(t, 'priority'):
                formatted.append({
                    "title": t.title,
                    "priority": t.priority.value if hasattr(t.priority, 'value') else str(t.priority)
                })
            elif isinstance(t, dict):
                formatted.append({
                    "title": t.get("title", "Unknown"),
                    "priority": t.get("priority", "medium")
                })
            else:
                # Fallback
                formatted.append({
                    "title": str(t),
                    "priority": "unknown"
                })
        return formatted
    
    def get_status(self) -> Dict[str, Any]:
        """
        Hole Status-Info über Meister-Bridge (für Debugging).
        
        Returns:
            Dict mit Status-Informationen
        """
        return {
            "connected": self.connected,
            "meister_available": MEISTER_AVAILABLE,
            "poc_path": str(MEISTER_POC_PATH),
            "connection_error": self.connection_error,
            "meister_instance": self.meister is not None
        }


# Convenience-Funktion für Tests
def test_bridge():
    """Test MeisterBridge connection."""
    print("=" * 60)
    print("Testing Meister-Bridge")
    print("=" * 60)
    
    bridge = MeisterBridge()
    
    print(f"\nStatus: {bridge.get_status()}")
    
    if bridge.connected:
        print("\n✅ Bridge connected successfully!")
        
        # Test session briefing
        print("\nTesting get_session_briefing()...")
        briefing = bridge.get_session_briefing()
        print(f"  Project: {briefing.get('project_name')}")
        print(f"  Components: {len(briefing.get('completed_components', []))}")
        
        # Test governance check
        print("\nTesting check_request()...")
        result = bridge.check_request("Build a calculator")
        print(f"  Allowed: {result['allowed']}")
        print(f"  Action: {result['action']}")
        
        # Test question
        print("\nTesting ask_question()...")
        answer = bridge.ask_question("What is the project architecture?")
        print(f"  Answer: {answer[:100]}...")
        
    else:
        print("\n⚠️ Bridge not connected (degraded mode)")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    test_bridge()
