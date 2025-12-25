"""
MeisterBridge v2 - Pluggable Orchestration Architecture

Integration of:
- Config-driven decision engine
- Model registry with dynamic loading
- Tool orchestrator for intelligent tool selection
- Hybrid routing (rules + LLM oracle)
"""

import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

# Add Meister POC to Python path
MEISTER_POC_PATH = Path(r"E:\Building_Agent\features\meister_poc\src")
sys.path.insert(0, str(MEISTER_POC_PATH))

# Import Meister components
try:
    from core.meister import Meister
    from core.governance import GovernanceDecision
    from core.context import ProjectContext
    MEISTER_AVAILABLE = True
except ImportError as e:
    print(f"[WARNING] Meister POC import failed: {e}")
    MEISTER_AVAILABLE = False
    Meister = None

# Import new orchestration components
from ba_components.interfaces import IOrchestrator, RoutingDecision
from ba_components.config_loader import get_config
from ba_components.models import get_registry
from ba_components.decision import HybridEngine
from ba_components.tools import get_tool_orchestrator
from ba_components.modules import get_module_registry, create_kontakt_module

# Phase 2.3: Import ToolService
from ba_components.repositories import create_tool_repository
from ba_components.services import create_tool_service

# WP 1.6: Import Memory Manager
from ba_memory_v2.core.memory_manager import MemoryManager


class MeisterBridgeV2(IOrchestrator):
    """
    Next-generation Meister Bridge with pluggable architecture.
    
    Features:
    - Config-driven (no hardcoded logic)
    - Hybrid decision engine (rules + LLM oracle)
    - Model registry with dynamic loading
    - Tool orchestrator integration
    - Backward compatible with v1
    """
    
    def __init__(self, config_path: Optional[str] = None, tool_loader=None):
        """Initialize MeisterBridge v2.
        
        Args:
            config_path: Optional config file path
            tool_loader: Optional FeatureToolLoader (Phase 1.3)
        """
        self.connected = False
        self.meister = None
        self.connection_error = None
        
        # Load config
        self.config = get_config(config_path)
        
        # Initialize registries
        self.model_registry = get_registry(config_path)
        self.tool_orchestrator = get_tool_orchestrator(tool_loader=tool_loader)  # Phase 1.3!
        self.module_registry = get_module_registry()  # NEW: Module Registry
        
        # Phase 2.3: Initialize ToolService (Service Layer)
        try:
            tool_repository = create_tool_repository(tool_loader)
            self.tool_service = create_tool_service(tool_repository, self.tool_orchestrator)
            print("[OK] ToolService initialized (Phase 2.3)")
        except Exception as e:
            print(f"[WARNING] ToolService failed: {e}")
            self.tool_service = None
        
        # Initialize decision engine
        self.decision_engine = HybridEngine(config_path)
        
        # WP 1.6: Initialize Memory Manager
        try:
            self.memory_manager = MemoryManager()
            print("[OK] Memory Manager initialized")
        except Exception as e:
            print(f"[WARNING] Memory Manager failed: {e}")
            self.memory_manager = None
        
        # Phase 2.3: Initialize Kontakt Module v2 with ToolService
        # Uses kontakt_v2 with LLM-based tool selection
        from ba_components.modules.kontakt_v2 import create_kontakt_module as create_kontakt_v2
        self.kontakt = create_kontakt_v2(
            tool_service=self.tool_service,  # Phase 2.3: ToolService!
            memory_manager=self.memory_manager
        )
        
        # Connect to Meister POC
        if not MEISTER_AVAILABLE:
            self.connection_error = "Meister POC imports not available"
            print("[WARNING] MeisterBridge v2: Running without Meister POC (degraded mode)")
            return
        
        try:
            self.meister = Meister()
            self.connected = True
            self.session_briefing = self.get_session_briefing()
            print("[OK] MeisterBridge v2 connected")
            print(f"     Decision Engine: {self.config.decision_engine_type}")
            print(f"     Core Model: {self.config.meister_core_model}")
        except Exception as e:
            self.connection_error = str(e)
            print(f"[ERROR] MeisterBridge v2 connection failed: {e}")
    
    # IOrchestrator Interface Implementation
    
    def route_request(self, message: str, context: Dict[str, Any]) -> RoutingDecision:
        """
        Route request using hybrid decision engine.
        
        Args:
            message: User message
            context: Context dict (must include 'chat_history')
        
        Returns:
            RoutingDecision
        """
        if not self.connected:
            # Fallback to Claude if offline
            return RoutingDecision(
                action="DELEGATE_CLAUDE_TOOLS",
                confidence=1.0,
                reason="Meister offline - using Claude fallback",
                context_needed=False,
                estimated_cost=0.01
            )
        
        # Use hybrid decision engine
        decision = self.decision_engine.decide(message, context)
        
        # If action is ANSWER_LOCALLY and no model selected, select one
        if decision.action == "ANSWER_LOCALLY" and not decision.selected_model:
            # Determine task type from message
            task_type = self._infer_task_type(message)
            decision.selected_model = self.decision_engine.select_model(
                task_type=task_type,
                complexity='medium'
            )
        
        return decision
    
    def answer_request(
        self,
        message: str,
        context: Dict[str, Any],
        model: Optional[str] = None
    ) -> str:
        """
        Answer request using specified or auto-selected model.
        
        Args:
            message: User message
            context: Context dict (must include 'chat_history')
            model: Optional model override
        
        Returns:
            Answer string
        """
        if not self.connected:
            return "Meister nicht verfügbar. Bitte versuche es später erneut."
        
        # Select model if not provided
        if not model:
            task_type = self._infer_task_type(message)
            model = self.decision_engine.select_model(task_type, 'medium')
        
        # CRITICAL: ALWAYS try to load model explicitly
        # ModelRegistry.load_model() is smart - it checks if already loaded
        # This prevents Ollama from loading during inference (causes timeouts)
        print(f"[MeisterBridge] Ensuring model is loaded: {model}")
        print(f"[MeisterBridge] This may take 30-60 seconds if not yet loaded...")
        
        success = self.model_registry.load_model(model)
        if not success:
            return f"Fehler: Modell {model} konnte nicht geladen werden."
        
        print(f"[MeisterBridge] Model ready: {model}")
        
        # NEW: Use Kontakt Module instead of direct Ollama call
        # Kontakt handles user-friendly communication
        return self._answer_via_module(message, context, model)
    
    def process_query(self, message: str, context: Dict[str, Any]) -> str:
        """
        Main entry point for processing user queries.
        
        Combines routing and execution:
        1. Routes query through decision engine
        2. Executes locally or returns delegation instruction
        3. Returns response string
        
        This is the method called by ba1_0_v3_with_tools.py chat()
        
        Args:
            message: User's message/query
            context: Context dict containing:
                - chat_history: List[Dict] - previous messages
                - current_model: str - current model name
        
        Returns:
            Response string
        """
        # Step 1: Route the request
        decision = self.route_request(message, context)
        
        print(f"[MeisterBridge V2] Route decision: {decision.action} (confidence: {decision.confidence:.2f})")
        print(f"[MeisterBridge V2] Reason: {decision.reason}")
        
        # Step 2: Handle based on routing decision
        if decision.action == "ANSWER_LOCALLY":
            # Answer locally with selected model
            model = decision.selected_model or self.config.meister_core_model
            return self.answer_request(message, context, model)
        
        elif decision.action == "DELEGATE_CLAUDE_TOOLS":
            # Should not happen with current implementation
            # But provide fallback
            return f"Diese Anfrage benötigt Tool-Zugriff via Claude API.\n\nGrund: {decision.reason}"
        
        elif decision.action == "DELEGATE_ORCHESTRATOR":
            # Should not happen with current implementation
            # But provide fallback
            return f"Diese Anfrage benötigt den Orchestrator.\n\nGrund: {decision.reason}"
        
        else:
            # Unknown action - fallback to local
            return self.answer_request(message, context)
    
    # Helper Methods
    
    def _infer_task_type(self, message: str) -> str:
        """Infer task type from message."""
        message_lower = message.lower()
        
        if any(kw in message_lower for kw in ['code', 'function', 'implement', 'debug']):
            return 'code'
        elif any(kw in message_lower for kw in ['architecture', 'design', 'pattern']):
            return 'architecture'
        elif any(kw in message_lower for kw in ['what', 'why', 'how', 'explain']):
            return 'general'
        else:
            return 'general'
    
    def _answer_via_module(self, message: str, context: Dict[str, Any], model: str) -> str:
        """
        Answer via specialized module (NEW WP 1.3).
        
        Meister orchestrates, modules communicate.
        Currently uses Kontakt module for all responses.
        
        Args:
            message: User message
            context: Context dict
            model: Selected model
        
        Returns:
            Response string
        """
        try:
            # Step 1: Select appropriate module
            # For now: Always use Kontakt (conversational specialist)
            # TODO WP 1.4: Use module_registry.select_module() for task-specific modules
            module_id = 'contact'
            
            print(f"[MeisterBridge] Delegating to module: {module_id}")
            
            # Step 2: Prepare context for module
            # Include session briefing from Meister
            module_context = {
                'session_briefing': self.session_briefing if hasattr(self, 'session_briefing') else {},
                'chat_history': context.get('chat_history', []),
                'selected_model': model
            }
            
            # Step 3: Execute module
            if module_id == 'contact':
                result = self.kontakt.execute(
                    task=message,
                    context=module_context,
                    constraints={'tone': 'friendly'}
                )
            else:
                # Fallback to direct Ollama call
                return self._answer_with_ollama(message, context, model)
            
            # Step 4: Return result
            if result['success']:
                print(f"[MeisterBridge] Module {module_id} executed successfully")
                return result['result']
            else:
                print(f"[MeisterBridge] Module {module_id} failed: {result.get('metadata', {}).get('error')}")
                return result['result']  # Error message from module
                
        except Exception as e:
            print(f"[ERROR] _answer_via_module failed: {e}")
            # Fallback to direct Ollama
            return self._answer_with_ollama(message, context, model)
    
    def _answer_with_ollama(
        self,
        message: str,
        context: Dict[str, Any],
        model: str
    ) -> str:
        """Answer using Ollama model with project context."""
        try:
            import os
            import json
            import requests
            
            ollama_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
            
            # SAFETY: Clean model name (remove any description after space)
            # "qwen2.5:7b: general_reasoning" → "qwen2.5:7b"
            if ' ' in model:
                model = model.split()[0].rstrip(':')
                print(f"[MeisterBridge] Cleaned model name to: {model}")
            
            # Build context
            briefing = self.session_briefing if hasattr(self, 'session_briefing') else {}
            
            context_parts = []
            context_parts.append("=== PROJECT KNOWLEDGE ===")
            context_parts.append(f"Project: {briefing.get('project_name', 'Building Agent')}")
            
            # Add components
            components = briefing.get('completed_components', [])
            if components:
                context_parts.append(f"\nComponents ({len(components)}):")
                for comp in components[:10]:
                    context_parts.append(f"  - {comp}")
            
            # Add decisions
            decisions = briefing.get('recent_decisions', [])
            if decisions:
                context_parts.append("\nKey Decisions:")
                for dec in decisions[:5]:
                    context_parts.append(f"  - {dec.get('topic')}: {dec.get('decision')}")
            
            context_text = "\n".join(context_parts)
            
            # Build messages
            messages = [
                {
                    "role": "system",
                    "content": f"You are BA (Building Agent) assistant.\n\n{context_text}\n\nAnswer concisely and helpfully."
                }
            ]
            
            # Add chat history
            chat_history = context.get('chat_history', [])
            for msg in chat_history[-10:]:
                if msg.get('role') in ['user', 'assistant']:
                    messages.append({
                        "role": msg['role'],
                        "content": msg['content']
                    })
            
            # Add current message
            messages.append({
                "role": "user",
                "content": message
            })
            
            # Call Ollama WITH STREAMING (prevents timeouts)
            print(f"[MeisterBridge] Calling Ollama (streaming)...")
            print(f"[MeisterBridge] Inference may take 30-120s on CPU...")
            
            # Use separate timeouts: connect vs read
            # Connect timeout: 30s (connection establishment)
            # Read timeout: None (no timeout while streaming chunks)
            response = requests.post(
                f"{ollama_url}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": True  # STREAMING prevents read timeouts!
                },
                stream=True,
                timeout=(30, None)  # (connect_timeout, read_timeout=None)
            )
            
            if response.status_code == 200:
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
                            
                            # Check if done
                            if chunk.get('done', False):
                                break
                        except json.JSONDecodeError:
                            continue
                
                answer = ''.join(answer_parts)
                print(f"[MeisterBridge] ✅ Answered with {model}")
                return answer.strip()
            else:
                return f"Fehler bei Ollama API: {response.status_code}"
                
        except Exception as e:
            print(f"[ERROR] _answer_with_ollama failed: {e}")
            return f"Fehler beim Beantworten: {e}"
    
    # Session Briefing (from v1)
    
    def get_session_briefing(self) -> Dict[str, Any]:
        """Get project context from Meister."""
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
            context: ProjectContext = self.meister.memory.get_context(topic=None)
            
            completed_components = [
                comp.name for comp in context.components
            ] if context.components else []
            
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
    
    def _format_decisions(self, decisions: List[Any]) -> List[Dict[str, str]]:
        """Format decisions for briefing."""
        formatted = []
        for d in decisions:
            if isinstance(d, dict):
                formatted.append({
                    "topic": d.get("topic", "Unknown"),
                    "decision": d.get("decision", "N/A"),
                    "decided_at": d.get("decided_at", "")
                })
            else:
                formatted.append({
                    "topic": str(d),
                    "decision": "",
                    "decided_at": ""
                })
        return formatted
    
    def _format_tasks(self, tasks: List[Any]) -> List[Dict[str, str]]:
        """Format tasks for briefing."""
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
                formatted.append({
                    "title": str(t),
                    "priority": "unknown"
                })
        return formatted
    
    # Governance (from v1)
    
    def check_request(self, request: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Governance check before execution."""
        if not self.connected:
            return {
                "allowed": True,
                "action": "ALLOW",
                "reason": "Meister offline (Fallback: ALLOW)",
                "rule_id": None,
                "confidence": 1.0,
                "matched_patterns": []
            }
        
        try:
            ba_context = context or {}
            ba_context["application"] = "building_agent"
            ba_context["timestamp"] = datetime.now().isoformat()
            
            decision: GovernanceDecision = self.meister.check_request(
                request=request,
                context=ba_context
            )
            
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
            return {
                "allowed": True,
                "action": "ALLOW",
                "reason": f"Check-Fehler (Fallback: ALLOW): {e}",
                "rule_id": None,
                "confidence": 0.0,
                "matched_patterns": []
            }
    
    # Status & Diagnostics
    
    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive status."""
        model_health = self.model_registry.health_check()
        tool_stats = self.tool_orchestrator.get_stats()
        
        return {
            "connected": self.connected,
            "meister_available": MEISTER_AVAILABLE,
            "connection_error": self.connection_error,
            "config": {
                "decision_engine": self.config.decision_engine_type,
                "core_model": self.config.meister_core_model,
            },
            "model_health": model_health,
            "tool_stats": tool_stats,
            "version": "2.0"
        }


# Singleton
_bridge_v2_instance: Optional[MeisterBridgeV2] = None

def get_bridge_v2(config_path: Optional[str] = None, tool_loader=None) -> MeisterBridgeV2:
    """Get MeisterBridge v2 singleton.
    
    Args:
        config_path: Optional config file path
        tool_loader: Optional FeatureToolLoader (Phase 1.3)
    """
    global _bridge_v2_instance
    
    if _bridge_v2_instance is None or config_path is not None or tool_loader is not None:
        _bridge_v2_instance = MeisterBridgeV2(config_path, tool_loader=tool_loader)
    
    return _bridge_v2_instance
