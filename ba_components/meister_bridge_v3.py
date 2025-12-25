"""
MeisterBridge V3 - Full Module Integration

P4.1: Integration aller BA-Module mit:
- Gegenspieler (Security, Validation)
- Memory Service (Conversation, Working, Long-term)
- Alle Module (Kontakt, Meister, Arbeiter, Analyzer, Coder)

Architecture:
    User → Gegenspieler → Kontakt → Meister → [Arbeiter|Analyzer|Coder]
                ↓              ↓          ↓
           Memory Service (shared)
"""

import sys
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
import logging

# Add paths
MEISTER_POC_PATH = Path(r"E:\Building_Agent\features\meister_poc\src")
sys.path.insert(0, str(MEISTER_POC_PATH))

# Import Meister POC (optional)
try:
    from core.meister import Meister as MeisterPOC
    from core.governance import GovernanceDecision
    from core.context import ProjectContext
    MEISTER_POC_AVAILABLE = True
except ImportError:
    MEISTER_POC_AVAILABLE = False
    MeisterPOC = None

# Import BA Components
from ba_components.interfaces import IOrchestrator, RoutingDecision
from ba_components.config_loader import get_config

# Import Services
from ba_components.services import (
    MemoryService,
    get_memory_service,
    ToolService,
    create_tool_service,
)

# Import Modules
from ba_components.modules.arbeiter import ArbeiterModul
from ba_components.modules.analyzer import AnalyzerModul
from ba_components.modules.coder import CoderModul
from ba_components.modules.meister import MeisterModul

# Import Gegenspieler
from ba_components.gegenspieler import (
    GegenspielerModul,
    ValidationAction,
    ConflictResolver,
    ResolutionStrategy,
)

# Import Module Registry
from ba_components.modules import get_module_registry

logger = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════
# ENUMS & DATA TYPES
# ═════════════════════════════════════════════════════════════

class ProcessingStage(Enum):
    """Processing pipeline stages."""
    INPUT_VALIDATION = "input_validation"
    INTENT_DETECTION = "intent_detection"
    ROUTING = "routing"
    EXECUTION = "execution"
    RESPONSE_VALIDATION = "response_validation"
    COMPLETE = "complete"


@dataclass
class ProcessingResult:
    """Result of message processing."""
    success: bool
    response: str
    stage: ProcessingStage
    module_used: Optional[str] = None
    model_used: Optional[str] = None
    gegenspieler_checks: int = 0
    blocked: bool = False
    block_reason: Optional[str] = None
    execution_time_ms: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'success': self.success,
            'response': self.response,
            'stage': self.stage.value,
            'module_used': self.module_used,
            'model_used': self.model_used,
            'gegenspieler_checks': self.gegenspieler_checks,
            'blocked': self.blocked,
            'block_reason': self.block_reason,
            'execution_time_ms': round(self.execution_time_ms, 2),
        }


# ═════════════════════════════════════════════════════════════
# TOOL LOADER ADAPTER
# ═════════════════════════════════════════════════════════════

class ToolLoaderAdapter:
    """
    Lightweight adapter that wraps FeatureToolLoader with ToolService-like API.
    
    Kontakt expects:
    - list_tools(context) -> ServiceResult with tool list
    - execute_tool(tool_id, parameters, context) -> ServiceResult
    
    This adapter provides that interface without the full ToolService stack.
    """
    
    def __init__(self, tool_loader):
        """Initialize with FeatureToolLoader."""
        self.loader = tool_loader
        logger.info(f"[ToolLoaderAdapter] Initialized with {len(tool_loader.loaded_tools)} tools")
    
    def list_tools(self, context=None) -> 'ServiceResultLike':
        """
        List available tools.
        
        Returns:
            ServiceResult-like object with tool list
        """
        try:
            tools = []
            for name, tool in self.loader.loaded_tools.items():
                tools.append({
                    'id': name,
                    'name': name,
                    'description': tool.description,
                    'category': getattr(tool, 'category', None),
                    'parameters': tool.parameters
                })
            
            return ServiceResultLike(success=True, data=tools)
        except Exception as e:
            logger.error(f"[ToolLoaderAdapter] list_tools failed: {e}")
            return ServiceResultLike(success=False, error=str(e))
    
    def execute_tool(
        self,
        tool_id: str,
        parameters: Dict[str, Any],
        context=None
    ) -> 'ServiceResultLike':
        """
        Execute a tool.
        
        Args:
            tool_id: Tool name
            parameters: Tool parameters
            context: Optional context (ignored)
            
        Returns:
            ServiceResult-like object with result
        """
        try:
            if tool_id not in self.loader.loaded_tools:
                return ServiceResultLike(
                    success=False,
                    error=f"Tool '{tool_id}' not found"
                )
            
            tool = self.loader.loaded_tools[tool_id]
            result = tool.execute(**parameters)
            
            if result.get('success', False):
                return ServiceResultLike(
                    success=True,
                    data=result.get('result'),
                    metadata={'tool_id': tool_id}
                )
            else:
                return ServiceResultLike(
                    success=False,
                    error=result.get('error', 'Execution failed'),
                    metadata={'tool_id': tool_id}
                )
                
        except Exception as e:
            logger.error(f"[ToolLoaderAdapter] execute_tool failed: {e}")
            return ServiceResultLike(success=False, error=str(e))


class ServiceResultLike:
    """
    Simple result class that mimics ServiceResult interface.
    
    Kontakt accesses:
    - .success
    - .data
    - .error
    - .metadata
    """
    
    def __init__(
        self,
        success: bool,
        data: Any = None,
        error: Optional[str] = None,
        metadata: Optional[Dict] = None
    ):
        self.success = success
        self.data = data
        self.error = error
        self.metadata = metadata or {}


# ═════════════════════════════════════════════════════════════
# MEISTER BRIDGE V3
# ═════════════════════════════════════════════════════════════

class MeisterBridgeV3(IOrchestrator):
    """
    MeisterBridge V3 - Full Module Integration.
    
    Pipeline:
    1. User Input → Gegenspieler (Input Validation)
    2. → Kontakt (Intent Detection, User Dialog)
    3. → Gegenspieler (Intent Validation)
    4. → Meister (Routing Decision)
    5. → Gegenspieler (Permission Check)
    6. → [Arbeiter|Analyzer|Coder] (Execution)
    7. → Gegenspieler (Response Validation)
    8. → User
    
    All modules share the MemoryService for context.
    """
    
    def __init__(
        self,
        config_path: Optional[str] = None,
        tool_loader: Optional[Any] = None,
        enable_gegenspieler: bool = True,
    ):
        """
        Initialize MeisterBridge V3.
        
        Args:
            config_path: Optional config file path
            tool_loader: Optional FeatureToolLoader
            enable_gegenspieler: Enable security validation (default: True)
        """
        self.connected = False
        self.connection_error = None
        self.enable_gegenspieler = enable_gegenspieler
        
        # Load config
        self.config = get_config(config_path)
        
        # Initialize Memory Service (shared by all modules)
        self.memory = get_memory_service()
        
        # Initialize Gegenspieler
        if enable_gegenspieler:
            from ba_components.core import Config as BAConfig, get_logger
            gs_config = BAConfig({})
            gs_logger = get_logger("Gegenspieler")
            self.gegenspieler = GegenspielerModul(gs_config, gs_logger)
            self.conflict_resolver = ConflictResolver()
            logger.info("Gegenspieler enabled")
        else:
            self.gegenspieler = None
            self.conflict_resolver = None
            logger.info("Gegenspieler disabled")
        
        # Initialize Modules
        self._init_modules(tool_loader)
        
        # Connect to Meister POC (optional, for legacy support)
        self._connect_meister_poc()
        
        # Statistics
        self._stats = {
            'total_requests': 0,
            'successful': 0,
            'blocked': 0,
            'errors': 0,
            'by_module': {},
        }
        
        logger.info(f"MeisterBridge V3 initialized (Gegenspieler: {enable_gegenspieler})")
    
    def _init_modules(self, tool_loader: Optional[Any]) -> None:
        """Initialize all BA modules."""
        from ba_components.core import Config as BAConfig, get_logger
        from ba_components.core.state import StateManager
        
        # Shared dependencies - use loaded config from YAML!
        config = BAConfig(self.config.config)  # WP 3.2 FIX: Pass actual config dict
        state_manager = StateManager()
        
        # Arbeiter - Tool Execution
        self.arbeiter = ArbeiterModul(
            config=config,
            logger=get_logger("Arbeiter"),
            state_manager=state_manager
        )
        
        # Analyzer - Code Analysis
        self.analyzer = AnalyzerModul(
            config=config,
            logger=get_logger("Analyzer")
        )
        
        # Coder - Code Generation
        self.coder = CoderModul(
            config=config,
            logger=get_logger("Coder"),
            analyzer=self.analyzer  # Pass analyzer for validation
        )
        
        # Meister - Orchestration
        self.meister = MeisterModul(
            config=config,
            logger=get_logger("Meister")
        )
        
        # Register modules with Meister
        self.meister.register_module('analyzer', self.analyzer)
        self.meister.register_module('coder', self.coder)
        self.meister.register_module('arbeiter', self.arbeiter)
        
        # Kontakt - User Dialog (from module registry)
        try:
            from ba_components.modules.kontakt_v2 import create_kontakt_module
            
            # Create a simple ToolService adapter for Kontakt
            tool_service = None
            try:
                from ba_components.helpers import get_tool_loader
                default_loader = get_tool_loader()
                
                # Create lightweight adapter that mimics ToolService API
                tool_service = ToolLoaderAdapter(default_loader)
                logger.info(f"ToolService adapter created with {len(default_loader.loaded_tools)} tools")
            except Exception as ts_err:
                logger.warning(f"Could not create ToolService: {ts_err}")
            
            self.kontakt = create_kontakt_module(
                tool_service=tool_service,  # Now has access to tools!
                memory_manager=None  # Uses MemoryService now
            )
        except Exception as e:
            logger.warning(f"Kontakt module init failed: {e}")
            self.kontakt = None
        
        # Module Registry
        self.module_registry = get_module_registry()
        
        logger.info("All modules initialized")
    
    def _connect_meister_poc(self) -> None:
        """Connect to Meister POC (legacy support)."""
        if not MEISTER_POC_AVAILABLE:
            self.connection_error = "Meister POC not available"
            logger.info("Running without Meister POC (standalone mode)")
            self.connected = True  # Still functional without POC
            return
        
        try:
            self.meister_poc = MeisterPOC()
            self.connected = True
            logger.info("Connected to Meister POC")
        except Exception as e:
            self.connection_error = str(e)
            self.connected = True  # Still functional
            logger.warning(f"Meister POC connection failed: {e}")
    
    # ═══════════════════════════════════════════════════════════
    # MAIN PROCESSING PIPELINE
    # ═══════════════════════════════════════════════════════════
    
    def process_query(self, message: str, context: Dict[str, Any]) -> str:
        """
        Main entry point for processing user queries.
        
        Full pipeline with Gegenspieler validation.
        
        Args:
            message: User message
            context: Context dict with chat_history
            
        Returns:
            Response string
        """
        import time
        start_time = time.time()
        
        self._stats['total_requests'] += 1
        
        # Add to conversation memory
        self.memory.add_message("user", message)
        
        try:
            result = self._process_with_pipeline(message, context)
            
            # Calculate execution time
            result.execution_time_ms = (time.time() - start_time) * 1000
            
            # Add response to memory (with error handling)
            if result.success and not result.blocked:
                try:
                    self.memory.add_message("assistant", result.response)
                except Exception as mem_err:
                    logger.warning(f"Memory add_message failed: {mem_err}")
                self._stats['successful'] += 1
            elif result.blocked:
                self._stats['blocked'] += 1
            
            # Track module usage
            if result.module_used:
                self._stats['by_module'][result.module_used] = \
                    self._stats['by_module'].get(result.module_used, 0) + 1
            
            return result.response
            
        except Exception as e:
            self._stats['errors'] += 1
            import traceback
            logger.error(f"process_query failed: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            return f"Fehler bei der Verarbeitung: {e}"
    
    def _process_with_pipeline(
        self,
        message: str,
        context: Dict[str, Any]
    ) -> ProcessingResult:
        """
        Process message through full pipeline.
        
        Args:
            message: User message
            context: Context dict
            
        Returns:
            ProcessingResult
        """
        gegenspieler_checks = 0
        
        # ─────────────────────────────────────────────────────────
        # STAGE 1: Input Validation (Gegenspieler)
        # ─────────────────────────────────────────────────────────
        if self.gegenspieler:
            input_result = self.gegenspieler.check_user_input(message)
            gegenspieler_checks += 1
            
            # Mini-Feature: Speichere Sicherheitsereignisse im Memory
            if input_result.action in [ValidationAction.BLOCK, ValidationAction.WARN, ValidationAction.ASK_USER]:
                self._store_security_event(
                    event_type=input_result.action.value,
                    reason=input_result.reason,
                    message_snippet=message[:100],
                    risk_level=input_result.risk_level.value if hasattr(input_result, 'risk_level') else 'unknown'
                )
            
            if input_result.action == ValidationAction.BLOCK:
                return ProcessingResult(
                    success=False,
                    response=f"🛑 Anfrage blockiert: {input_result.reason}",
                    stage=ProcessingStage.INPUT_VALIDATION,
                    gegenspieler_checks=gegenspieler_checks,
                    blocked=True,
                    block_reason=input_result.reason,
                )
            
            if input_result.action == ValidationAction.ASK_USER:
                return ProcessingResult(
                    success=True,
                    response=f"⚠️ Sicherheitsabfrage: {input_result.reason}\n\nMöchtest du fortfahren? (ja/nein)",
                    stage=ProcessingStage.INPUT_VALIDATION,
                    gegenspieler_checks=gegenspieler_checks,
                )
        
        # ─────────────────────────────────────────────────────────
        # STAGE 2: Intent Detection & Routing
        # ─────────────────────────────────────────────────────────
        routing = self._determine_routing(message, context)
        
        # WP 3.2: CLARIFICATION CHECK
        if routing.get('needs_clarification'):
            options = routing.get('clarification_options', [])
            confidence = routing.get('confidence', 0.0)
            
            # Build clarification response (ASCII-safe)
            response_parts = [
                f"[?] Ich bin mir nicht ganz sicher, was du meinst (Konfidenz: {confidence:.0%}).",
                "",
                "Bitte waehle eine der folgenden Optionen oder formuliere deine Anfrage genauer:",
                ""
            ]
            
            for i, option in enumerate(options, 1):
                response_parts.append(f"  {i}. {option}")
            
            response_parts.append("")
            response_parts.append("Tipp: Je praeziser deine Anfrage, desto besser kann ich helfen!")
            
            clarification_response = "\n".join(response_parts)
            
            return ProcessingResult(
                success=True,
                response=clarification_response,
                stage=ProcessingStage.INTENT_DETECTION,
                module_used='kontakt',
                gegenspieler_checks=gegenspieler_checks,
            )
        
        # ─────────────────────────────────────────────────────────
        # STAGE 3: Permission Check (Gegenspieler)
        # ─────────────────────────────────────────────────────────
        if self.gegenspieler and routing.get('requires_tools'):
            tools = routing.get('tools', [])
            for tool in tools:
                perm_result = self.gegenspieler.check_permission(
                    tool_name=tool.get('name', 'unknown'),
                    params=tool.get('params', {})
                )
                gegenspieler_checks += 1
                
                if perm_result.action == ValidationAction.BLOCK:
                    return ProcessingResult(
                        success=False,
                        response=f"🛑 Tool blockiert: {perm_result.reason}",
                        stage=ProcessingStage.ROUTING,
                        gegenspieler_checks=gegenspieler_checks,
                        blocked=True,
                        block_reason=perm_result.reason,
                    )
        
        # ─────────────────────────────────────────────────────────
        # STAGE 4: Execution
        # ─────────────────────────────────────────────────────────
        target_module = routing.get('module', 'kontakt')
        response, module_used, model_used = self._execute_module(
            target_module, message, context
        )
        
        # ─────────────────────────────────────────────────────────
        # STAGE 5: Response Validation (Gegenspieler)
        # ─────────────────────────────────────────────────────────
        if self.gegenspieler:
            resp_result = self.gegenspieler.check_response(
                response_text=response,
                tool_results=[],
                logs=[]
            )
            gegenspieler_checks += 1
            
            if resp_result.action == ValidationAction.FIX and resp_result.correction:
                response = resp_result.correction
                logger.info("Response corrected by Gegenspieler")
        
        return ProcessingResult(
            success=True,
            response=response,
            stage=ProcessingStage.COMPLETE,
            module_used=module_used,
            model_used=model_used,
            gegenspieler_checks=gegenspieler_checks,
        )
    
    def _determine_routing(
        self,
        message: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Determine which module should handle the request.
        
        Uses Meister module for task classification.
        WP 3.2: Supports clarification flow for ambiguous requests.
        
        Args:
            message: User message
            context: Context dict
            
        Returns:
            Routing dict with module, action, clarification info, etc.
        """
        # Use Meister's task classifier (now LLM-based if enabled)
        classification = self.meister.classify_task(message)
        
        # Map task_type to action
        task_type = classification.get('task_type', 'unknown')
        target = classification.get('target', 'self')
        
        # WP 3.2: Check if clarification is needed
        needs_clarification = classification.get('needs_clarification', False)
        clarification_options = classification.get('clarification_options', [])
        
        # Determine if tools are needed
        requires_tools = task_type in ['execute', 'analyze'] or classification.get('requires_tools', False)
        
        # Determine action based on task type
        action_mapping = {
            'analyze': 'CODE_ANALYSIS',
            'generate': 'CODE_GENERATION',
            'refactor': 'REFACTOR',
            'execute': 'TOOL_CALL',
            'composite': 'MULTI_STEP',
            'unknown': 'RESPOND',
        }
        
        # Map target to module name
        module_mapping = {
            'analyzer': 'analyzer',
            'coder': 'coder',
            'arbeiter': 'arbeiter',
            'kontakt': 'kontakt',
            'self': 'kontakt',  # Default to kontakt for unknown
        }
        
        result = {
            'module': module_mapping.get(target, 'kontakt'),
            'action': action_mapping.get(task_type, 'RESPOND'),
            'requires_tools': requires_tools,
            'tools': classification.get('suggested_tools', []),
            'confidence': classification.get('confidence', 0.8),
            'reason': f"Task classified as {task_type}, delegating to {target}",
            'llm_classification': classification.get('llm_classification', False),
        }
        
        # WP 3.2: Add clarification info if needed
        if needs_clarification:
            result['needs_clarification'] = True
            result['clarification_options'] = clarification_options
            result['module'] = 'kontakt'  # Rückfragen immer über Kontakt
            result['action'] = 'CLARIFY'
            result['reason'] = f"Anfrage unklar (confidence: {classification.get('confidence', 0):.2f}), Rückfrage nötig"
        
        return result
    
    def _execute_module(
        self,
        module_name: str,
        message: str,
        context: Dict[str, Any]
    ) -> Tuple[str, str, Optional[str]]:
        """
        Execute the appropriate module.
        
        Args:
            module_name: Module to execute
            message: User message
            context: Context dict
            
        Returns:
            Tuple of (response, module_used, model_used)
        """
        model_used = None
        
        try:
            if module_name == 'arbeiter':
                # Tool execution - only if a specific tool is mentioned
                # Otherwise fall through to kontakt
                # (Legacy "echo" tool removed - was causing errors)
                
                # Check if message mentions a specific tool
                known_tools = ['list_directory', 'read_file', 'write_file', 'search_web', 'fetch_url']
                has_tool_request = any(tool in message.lower() for tool in known_tools)
                
                if has_tool_request:
                    # Let Meister orchestrate the tool call
                    result = self.meister.orchestrate(
                        task=message,
                        context={'message': message}  # Let Arbeiter figure out the tool
                    )
                    if result.success:
                        return str(result.result), 'arbeiter', model_used
                
                # Fallback to Kontakt for dialog
                if self.kontakt:
                    result = self.kontakt.execute(
                        task=message,
                        context={
                            'chat_history': context.get('chat_history', []),
                            'system_prompt': context.get('system_prompt', '')
                        },
                        constraints={}
                    )
                    return result.get('result', 'Keine Antwort'), 'kontakt', model_used
                else:
                    return self._simple_response(message, context)
            
            elif module_name == 'analyzer':
                # Code analysis - need code from context
                code = context.get('code', '')
                if not code:
                    return "Kein Code zum Analysieren übergeben.", 'analyzer', model_used
                result = self.analyzer.analyze_code(code, language='python')
                response = f"Qualität: {result.quality_score}%, Issues: {len(result.issues)}"
                return response, 'analyzer', model_used
            
            elif module_name == 'coder':
                # Code generation
                result = self.coder.generate_code(message)
                if result.success:
                    response = f"```python\n{result.code}\n```"
                else:
                    response = f"Generierung fehlgeschlagen: {result.warnings}"
                return response, 'coder', model_used
            
            elif module_name == 'kontakt' and self.kontakt:
                # User dialog - pass system_prompt from GUI context!
                result = self.kontakt.execute(
                    task=message,
                    context={
                        'chat_history': context.get('chat_history', []),
                        'system_prompt': context.get('system_prompt', '')  # KB-enriched!
                    },
                    constraints={}
                )
                return result.get('result', 'Keine Antwort'), 'kontakt', model_used
            
            else:
                # Fallback to simple response
                return self._simple_response(message, context)
                
        except Exception as e:
            logger.error(f"Module {module_name} execution failed: {e}")
            return f"Fehler in Modul {module_name}: {e}", module_name, model_used
    
    def _simple_response(
        self,
        message: str,
        context: Dict[str, Any]
    ) -> Tuple[str, str, Optional[str]]:
        """
        Simple fallback response without external model.
        
        For greetings and simple queries.
        """
        message_lower = message.lower().strip()
        
        # Greetings
        if message_lower in ['hallo', 'hi', 'hey', 'guten tag', 'moin']:
            return "Hallo! Ich bin BA, dein Building Agent. Wie kann ich dir helfen?", 'fallback', None
        
        # Status
        if 'status' in message_lower:
            stats = self.get_stats()
            return f"BA Status: {stats['total_requests']} Anfragen, {stats['successful']} erfolgreich", 'fallback', None
        
        # Help
        if message_lower in ['hilfe', 'help', '?']:
            return (
                "Ich kann dir bei folgenden Aufgaben helfen:\n"
                "• Code analysieren und generieren\n"
                "• Projekte verwalten\n"
                "• Fragen beantworten\n\n"
                "Frag einfach!"
            ), 'fallback', None
        
        # Default
        return (
            f"Ich habe deine Anfrage verstanden: '{message[:50]}...'\n"
            "Leider kann ich gerade nicht mit dem vollständigen System antworten."
        ), 'fallback', None
    
    # ═══════════════════════════════════════════════════════════
    # IOrchestrator INTERFACE
    # ═══════════════════════════════════════════════════════════
    
    def route_request(self, message: str, context: Dict[str, Any]) -> RoutingDecision:
        """Route request (IOrchestrator interface)."""
        routing = self._determine_routing(message, context)
        
        return RoutingDecision(
            action=routing.get('action', 'ANSWER_LOCALLY'),
            confidence=routing.get('confidence', 0.8),
            reason=routing.get('reason', 'Default routing'),
            context_needed=False,
            estimated_cost=0.0,
            selected_model=None,
        )
    
    def answer_request(
        self,
        message: str,
        context: Dict[str, Any],
        model: Optional[str] = None
    ) -> str:
        """Answer request (IOrchestrator interface)."""
        return self.process_query(message, context)
    
    # ═══════════════════════════════════════════════════════════
    # GEGENSPIELER INTEGRATION
    # ═══════════════════════════════════════════════════════════
    
    def challenge_decision(
        self,
        decision: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Let Gegenspieler challenge a Meister decision.
        
        Args:
            decision: Meister's routing decision
            context: Context dict
            
        Returns:
            Challenge result
        """
        if not self.gegenspieler:
            return {'approved': True, 'reason': 'Gegenspieler disabled'}
        
        # Gegenspieler expects a dict with these keys
        meister_decision = {
            'target': decision.get('module', 'kontakt'),
            'action': decision.get('action', 'RESPOND'),
            'confidence': decision.get('confidence', 0.8),
            'reason': decision.get('reason', ''),
            'available_modules': ['kontakt', 'arbeiter', 'analyzer', 'coder'],
        }
        
        resolution = self.gegenspieler.challenge_meister_decision(
            meister_decision, context
        )
        
        return {
            'approved': resolution.approved,
            'strategy': resolution.strategy.value,
            'ask_user': resolution.ask_user,
            'message': resolution.user_message,
        }
    
    # ═══════════════════════════════════════════════════════════
    # STATUS & STATISTICS
    # ═══════════════════════════════════════════════════════════
    
    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive status."""
        gegenspieler_stats = None
        if self.gegenspieler:
            gegenspieler_stats = self.gegenspieler.get_stats()
        
        return {
            'connected': self.connected,
            'connection_error': self.connection_error,
            'meister_poc_available': MEISTER_POC_AVAILABLE,
            'gegenspieler_enabled': self.gegenspieler is not None,
            'gegenspieler_stats': gegenspieler_stats,
            'memory_stats': self.memory.get_stats() if self.memory else None,
            'modules': {
                'kontakt': self.kontakt is not None,
                'meister': self.meister is not None,
                'arbeiter': self.arbeiter is not None,
                'analyzer': self.analyzer is not None,
                'coder': self.coder is not None,
            },
            'version': '3.0',
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get processing statistics."""
        return dict(self._stats)
    
    def reset_stats(self) -> None:
        """Reset statistics."""
        self._stats = {
            'total_requests': 0,
            'successful': 0,
            'blocked': 0,
            'errors': 0,
            'by_module': {},
        }
    
    # ═══════════════════════════════════════════════════════════
    # SECURITY MEMORY (Mini-Feature)
    # ═══════════════════════════════════════════════════════════
    
    def _store_security_event(
        self,
        event_type: str,
        reason: str,
        message_snippet: str,
        risk_level: str = 'unknown'
    ) -> None:
        """
        Speichere Sicherheitsereignis im Memory.
        
        - Working Memory: Letztes Event (kurzfristig)
        - Long-term Memory: Bei wiederholten/kritischen Events
        
        Args:
            event_type: block, warn, ask_user
            reason: Grund für das Event
            message_snippet: Anonym. Ausschnitt der Nachricht
            risk_level: safe, low, medium, high, critical
        """
        from datetime import datetime
        
        event = {
            'type': event_type,
            'reason': reason,
            'risk_level': risk_level,
            'timestamp': datetime.now().isoformat(),
        }
        
        # Working Memory: Letztes Security Event (für Kontext)
        self.memory.set_working('security:last_event', event)
        
        # Zähle Events pro Session
        event_count = self.memory.get_working('security:event_count', 0)
        self.memory.set_working('security:event_count', event_count + 1)
        
        # Bei kritischen Events oder wiederholten Verstößen: Long-term Memory
        if risk_level in ['high', 'critical'] or event_count >= 3:
            doc_id = self.memory.store_fact(
                content=f"Sicherheitsereignis: {event_type} - {reason}",
                collection='security_events',
                title=f"Security: {event_type}",
                metadata={
                    'event_type': event_type,
                    'risk_level': risk_level,
                    'session_event_count': event_count + 1,
                }
            )
            if doc_id:
                logger.info(f"Security event stored in long-term memory: {event_type} (id={doc_id})")
            else:
                logger.debug(f"Security event not persisted (Long-term Memory unavailable): {event_type}")
    
    def get_security_context(self) -> Dict[str, Any]:
        """
        Hole Sicherheitskontext für aktuelle Session.
        
        Returns:
            Dict mit letztem Event und Event-Count
        """
        return {
            'last_event': self.memory.get_working('security:last_event'),
            'event_count': self.memory.get_working('security:event_count', 0),
        }
    
    def search_security_history(self, query: str = "Sicherheit", top_k: int = 5) -> List[Dict]:
        """
        Suche in Sicherheits-Historie (Long-term Memory).
        
        Args:
            query: Suchanfrage
            top_k: Anzahl Ergebnisse
            
        Returns:
            Liste von Sicherheitsereignissen
        """
        entries = self.memory.search_facts(
            query=query,
            collection='security_events',
            top_k=top_k
        )
        return [e.to_dict() for e in entries]


# ═════════════════════════════════════════════════════════════
# SINGLETON & FACTORY
# ═════════════════════════════════════════════════════════════

_bridge_v3_instance: Optional[MeisterBridgeV3] = None


def get_bridge_v3(
    config_path: Optional[str] = None,
    tool_loader: Optional[Any] = None,
    enable_gegenspieler: bool = True,
    force_new: bool = False,
) -> MeisterBridgeV3:
    """
    Get MeisterBridge V3 singleton.
    
    Args:
        config_path: Optional config file path
        tool_loader: Optional FeatureToolLoader
        enable_gegenspieler: Enable security validation
        force_new: Force create new instance
        
    Returns:
        MeisterBridgeV3 instance
    """
    global _bridge_v3_instance
    
    if _bridge_v3_instance is None or force_new:
        _bridge_v3_instance = MeisterBridgeV3(
            config_path=config_path,
            tool_loader=tool_loader,
            enable_gegenspieler=enable_gegenspieler,
        )
    
    return _bridge_v3_instance


def reset_bridge_v3() -> None:
    """Reset the singleton (for tests)."""
    global _bridge_v3_instance
    _bridge_v3_instance = None


# ═════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═════════════════════════════════════════════════════════════

__all__ = [
    'MeisterBridgeV3',
    'ProcessingResult',
    'ProcessingStage',
    'get_bridge_v3',
    'reset_bridge_v3',
]
