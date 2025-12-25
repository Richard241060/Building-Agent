"""
BA Modules - Meister

The Meister module is the central orchestrator that:
- Receives tasks from Kontakt
- Delegates to Arbeiter, Analyzer, Coder
- Coordinates multi-step workflows
- Manages task context and results

Design:
- Integrates with all other modules
- Uses Foundation services (Config, Logging, State)
- Supports workflow chaining
- Validates results before returning

Usage:
    from ba_components.modules import MeisterModul
    
    meister = MeisterModul(config, logger)
    meister.register_module('analyzer', analyzer)
    meister.register_module('coder', coder)
    
    result = meister.orchestrate(
        task="Analyze and improve this code",
        context={'code': source_code}
    )
"""

from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import traceback

from ba_components.core import (
    Config,
    BALogger,
    PerformanceTracker,
)
from ba_components.core.state import StateManager, TaskStatus

# Optional: LLM-basierter Task Classifier
try:
    from ba_components.modules.task_intent_classifier import (
        TaskIntentClassifier,
        TaskClassification,
        TaskIntent,
        TargetModule,
    )
    LLM_CLASSIFIER_AVAILABLE = True
except ImportError:
    LLM_CLASSIFIER_AVAILABLE = False


# ═════════════════════════════════════════════════════════════
# TASK TYPES
# ═════════════════════════════════════════════════════════════

class TaskType(Enum):
    """Type of task for routing."""
    ANALYZE = "analyze"
    GENERATE = "generate"
    REFACTOR = "refactor"
    EXECUTE = "execute"
    COMPOSITE = "composite"  # Multi-step
    UNKNOWN = "unknown"


class DelegationTarget(Enum):
    """Available modules for delegation."""
    ANALYZER = "analyzer"
    CODER = "coder"
    ARBEITER = "arbeiter"
    KONTAKT = "kontakt"
    SELF = "self"  # Handle in Meister


@dataclass
class TaskRequest:
    """Request for task orchestration."""
    task: str
    task_type: TaskType = TaskType.UNKNOWN
    context: Dict[str, Any] = field(default_factory=dict)
    priority: int = 5  # 1-10, higher = more important
    timeout: Optional[float] = None  # Seconds
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'task': self.task,
            'task_type': self.task_type.value,
            'context': self.context,
            'priority': self.priority,
            'timeout': self.timeout,
        }


@dataclass
class TaskResult:
    """Result of task orchestration."""
    success: bool
    result: Any
    task_type: TaskType
    delegated_to: List[str] = field(default_factory=list)
    steps: List[Dict[str, Any]] = field(default_factory=list)
    duration_ms: float = 0.0
    error: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'success': self.success,
            'result': self.result if isinstance(self.result, (str, int, float, bool, list, dict)) else str(self.result),
            'task_type': self.task_type.value,
            'delegated_to': self.delegated_to,
            'steps': self.steps,
            'duration_ms': round(self.duration_ms, 2),
            'error': self.error,
            'timestamp': self.timestamp.isoformat(),
        }


# ═════════════════════════════════════════════════════════════
# TASK CLASSIFIER
# ═════════════════════════════════════════════════════════════

class TaskClassifier:
    """
    Classifies tasks to determine routing.
    
    Uses keyword matching and patterns to identify task types.
    """
    
    # Keywords for each task type
    ANALYZE_KEYWORDS = [
        'analyze', 'analyse', 'check', 'review', 'inspect',
        'quality', 'metrics', 'complexity', 'lint', 'validate',
        'untersuche', 'prüfe', 'analysiere'
    ]
    
    GENERATE_KEYWORDS = [
        'create', 'generate', 'write', 'make',
        'implement', 'function', 'class', 'module',
        'erstelle', 'generiere', 'schreibe', 'baue'
    ]
    
    REFACTOR_KEYWORDS = [
        'refactor', 'improve', 'optimize', 'clean', 'fix',
        'restructure', 'simplify', 'enhance',
        'verbessere', 'optimiere', 'bereinige'
    ]
    
    EXECUTE_KEYWORDS = [
        'run', 'execute', 'do', 'perform', 'call',
        'invoke', 'trigger', 'start',
        'führe aus', 'starte', 'rufe auf'
    ]
    
    # DIALOG keywords - these should go to Kontakt, NOT Arbeiter
    DIALOG_KEYWORDS = [
        'explain', 'describe', 'what is', 'who is', 'tell me',
        'how does', 'why', 'help', 'question',
        'erkläre', 'erklär', 'beschreibe', 'was ist', 'wer ist',
        'erzähl', 'sag mir', 'wie funktioniert', 'warum', 'hilfe',
        'architektur', 'kennst du', 'weißt du', 'kannst du'
    ]
    
    def classify(self, task: str) -> TaskType:
        """
        Classify a task string.
        
        Args:
            task: Task description
            
        Returns:
            TaskType
        """
        task_lower = task.lower()
        
        # PRIORITY 1: Dialog/explanation requests → UNKNOWN (goes to Kontakt)
        # Check this FIRST to avoid misrouting "erkläre" to Arbeiter
        if any(kw in task_lower for kw in self.DIALOG_KEYWORDS):
            return TaskType.UNKNOWN
        
        # Check for composite (multiple actions)
        action_count = sum([
            any(kw in task_lower for kw in self.ANALYZE_KEYWORDS),
            any(kw in task_lower for kw in self.GENERATE_KEYWORDS),
            any(kw in task_lower for kw in self.REFACTOR_KEYWORDS),
            any(kw in task_lower for kw in self.EXECUTE_KEYWORDS),
        ])
        
        if action_count > 1:
            return TaskType.COMPOSITE
        
        # Single action classification
        if any(kw in task_lower for kw in self.ANALYZE_KEYWORDS):
            return TaskType.ANALYZE
        
        if any(kw in task_lower for kw in self.GENERATE_KEYWORDS):
            return TaskType.GENERATE
        
        if any(kw in task_lower for kw in self.REFACTOR_KEYWORDS):
            return TaskType.REFACTOR
        
        if any(kw in task_lower for kw in self.EXECUTE_KEYWORDS):
            return TaskType.EXECUTE
        
        return TaskType.UNKNOWN
    
    def get_delegation_target(self, task_type: TaskType) -> DelegationTarget:
        """
        Get the module to delegate to based on task type.
        
        Args:
            task_type: Classified task type
            
        Returns:
            DelegationTarget
        """
        mapping = {
            TaskType.ANALYZE: DelegationTarget.ANALYZER,
            TaskType.GENERATE: DelegationTarget.CODER,
            TaskType.REFACTOR: DelegationTarget.CODER,
            TaskType.EXECUTE: DelegationTarget.ARBEITER,
            TaskType.COMPOSITE: DelegationTarget.SELF,
            TaskType.UNKNOWN: DelegationTarget.SELF,
        }
        return mapping.get(task_type, DelegationTarget.SELF)


# ═════════════════════════════════════════════════════════════
# WORKFLOW ENGINE
# ═════════════════════════════════════════════════════════════

@dataclass
class WorkflowStep:
    """A step in a workflow."""
    name: str
    module: str
    action: str
    params: Dict[str, Any] = field(default_factory=dict)
    depends_on: Optional[str] = None  # Previous step name


class WorkflowEngine:
    """
    Executes multi-step workflows.
    
    Supports:
    - Sequential execution
    - Dependency resolution
    - Result passing between steps
    """
    
    def __init__(self, logger: BALogger):
        self._logger = logger
        self._modules: Dict[str, Any] = {}
    
    def register_module(self, name: str, module: Any) -> None:
        """Register a module for workflow execution."""
        self._modules[name] = module
    
    def execute_workflow(
        self,
        steps: List[WorkflowStep],
        initial_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute a workflow.
        
        Args:
            steps: List of workflow steps
            initial_context: Starting context
            
        Returns:
            Dict with results from all steps
        """
        results = {}
        context = initial_context.copy()
        
        for step in steps:
            try:
                # Check dependencies
                if step.depends_on and step.depends_on not in results:
                    raise ValueError(f"Missing dependency: {step.depends_on}")
                
                # Get module
                module = self._modules.get(step.module)
                if not module:
                    results[step.name] = {
                        'success': False,
                        'error': f"Module not found: {step.module}"
                    }
                    continue
                
                # Get action method
                action_method = getattr(module, step.action, None)
                if not action_method:
                    results[step.name] = {
                        'success': False,
                        'error': f"Action not found: {step.action}"
                    }
                    continue
                
                # Build params with context
                params = {**step.params}
                if step.depends_on:
                    params['previous_result'] = results[step.depends_on]
                
                # Execute
                self._logger.debug(f"Executing step: {step.name}")
                result = action_method(**params)
                
                results[step.name] = {
                    'success': True,
                    'result': result
                }
                
            except Exception as e:
                self._logger.error(f"Step {step.name} failed: {e}")
                results[step.name] = {
                    'success': False,
                    'error': str(e)
                }
        
        return results


# ═════════════════════════════════════════════════════════════
# MEISTER MODULE
# ═════════════════════════════════════════════════════════════

class MeisterModul:
    """
    Central orchestrator module.
    
    Coordinates tasks between all other modules:
    - Classifies incoming tasks
    - Delegates to appropriate modules
    - Handles multi-step workflows
    - Manages task state and results
    
    Example:
        >>> meister = MeisterModul(config, logger)
        >>> meister.register_module('analyzer', analyzer)
        >>> meister.register_module('coder', coder)
        >>> result = meister.orchestrate("Analyze this code", {'code': source})
    """
    
    def __init__(
        self,
        config: Config,
        logger: BALogger,
        performance_tracker: Optional[PerformanceTracker] = None
    ):
        """
        Initialize Meister module.
        
        Args:
            config: Configuration
            logger: Logger instance
            performance_tracker: Optional performance tracker
        """
        self._config = config
        self._logger = logger.with_context(module='meister')
        self._perf = performance_tracker or PerformanceTracker()
        
        # Task classification
        self._classifier = TaskClassifier()  # Keyword-basiert (Fallback)
        self._llm_classifier: Optional[TaskIntentClassifier] = None
        
        # Feature-Flag: LLM-basierte Task-Klassifikation
        self._use_llm_classification = config.get(
            'meister.use_llm_task_classification', 
            False
        )
        
        if self._use_llm_classification and LLM_CLASSIFIER_AVAILABLE:
            try:
                self._llm_classifier = TaskIntentClassifier()
                self._logger.info("LLM Task Classifier aktiviert")
            except Exception as e:
                self._logger.warning(f"LLM Classifier nicht verfügbar: {e}")
                self._use_llm_classification = False
        
        # Module registry
        self._modules: Dict[str, Any] = {}
        
        # Workflow engine
        self._workflow = WorkflowEngine(self._logger)
        
        # State manager for task tracking
        self._state = StateManager()
        
        # Statistics
        self._stats = {
            'total_tasks': 0,
            'successful_tasks': 0,
            'failed_tasks': 0,
            'by_type': {},
            'by_module': {},
        }
        
        self._logger.info("Meister module initialized")
    
    def register_module(self, name: str, module: Any) -> None:
        """
        Register a module for delegation.
        
        Args:
            name: Module name (analyzer, coder, arbeiter, kontakt)
            module: Module instance
        """
        self._modules[name] = module
        self._workflow.register_module(name, module)
        self._logger.info(f"Module registered: {name}")
    
    def get_registered_modules(self) -> List[str]:
        """Get list of registered module names."""
        return list(self._modules.keys())
    
    def orchestrate(
        self,
        task: str,
        context: Optional[Dict[str, Any]] = None,
        priority: int = 5,
        timeout: Optional[float] = None
    ) -> TaskResult:
        """
        Orchestrate a task.
        
        Args:
            task: Task description
            context: Optional context data
            priority: Task priority (1-10)
            timeout: Optional timeout in seconds
            
        Returns:
            TaskResult
        """
        start_time = datetime.now()
        self._stats['total_tasks'] += 1
        
        # Create task context in state manager
        task_ctx = self._state.create_task_context(task)
        
        try:
            # Classify task
            task_type = self._classifier.classify(task)
            self._stats['by_type'][task_type.value] = \
                self._stats['by_type'].get(task_type.value, 0) + 1
            
            # Get delegation target
            target = self._classifier.get_delegation_target(task_type)
            
            # Create request
            request = TaskRequest(
                task=task,
                task_type=task_type,
                context=context or {},
                priority=priority,
                timeout=timeout
            )
            
            self._logger.info(
                f"Orchestrating task",
                extra={
                    'task_type': task_type.value,
                    'target': target.value,
                    'priority': priority
                }
            )
            
            # Execute based on target
            with self._perf.measure(f"orchestrate_{task_type.value}"):
                if target == DelegationTarget.SELF:
                    result = self._handle_composite(request)
                else:
                    result = self._delegate(request, target)
            
            # Update state
            task_ctx.add_tool_result('orchestration', {'delegated_to': result.delegated_to})
            task_ctx.mark_completed()
            self._state.clear_task_context(task_ctx.task_id)
            
            # Update stats
            if result.success:
                self._stats['successful_tasks'] += 1
            else:
                self._stats['failed_tasks'] += 1
            
            # Calculate duration
            duration = (datetime.now() - start_time).total_seconds() * 1000
            result.duration_ms = duration
            
            return result
            
        except Exception as e:
            self._stats['failed_tasks'] += 1
            self._logger.error(f"Orchestration failed: {e}")
            
            # Fail the task
            task_ctx.mark_failed(str(e))
            self._state.clear_task_context(task_ctx.task_id)
            
            duration = (datetime.now() - start_time).total_seconds() * 1000
            
            return TaskResult(
                success=False,
                result=None,
                task_type=TaskType.UNKNOWN,
                error=str(e),
                duration_ms=duration
            )
    
    def _delegate(self, request: TaskRequest, target: DelegationTarget) -> TaskResult:
        """
        Delegate task to a specific module.
        
        Args:
            request: Task request
            target: Delegation target
            
        Returns:
            TaskResult
        """
        module_name = target.value
        module = self._modules.get(module_name)
        
        if not module:
            return TaskResult(
                success=False,
                result=None,
                task_type=request.task_type,
                error=f"Module not registered: {module_name}"
            )
        
        # Update stats
        self._stats['by_module'][module_name] = \
            self._stats['by_module'].get(module_name, 0) + 1
        
        steps = []
        
        try:
            # Execute based on task type
            if target == DelegationTarget.ANALYZER:
                result = self._execute_analyzer(module, request)
            elif target == DelegationTarget.CODER:
                result = self._execute_coder(module, request)
            elif target == DelegationTarget.ARBEITER:
                result = self._execute_arbeiter(module, request)
            else:
                result = None
            
            steps.append({
                'module': module_name,
                'success': result is not None,
                'result_type': type(result).__name__ if result else None
            })
            
            return TaskResult(
                success=True,
                result=result,
                task_type=request.task_type,
                delegated_to=[module_name],
                steps=steps
            )
            
        except Exception as e:
            self._logger.error(f"Delegation to {module_name} failed: {e}")
            steps.append({
                'module': module_name,
                'success': False,
                'error': str(e)
            })
            
            return TaskResult(
                success=False,
                result=None,
                task_type=request.task_type,
                delegated_to=[module_name],
                steps=steps,
                error=str(e)
            )
    
    def _execute_analyzer(self, module: Any, request: TaskRequest) -> Any:
        """Execute analyzer module."""
        code = request.context.get('code', '')
        language = request.context.get('language', 'python')
        
        if hasattr(module, 'analyze_code'):
            return module.analyze_code(code, language)
        elif hasattr(module, 'analyze'):
            return module.analyze(code, language)
        else:
            raise AttributeError("Analyzer has no analyze method")
    
    def _execute_coder(self, module: Any, request: TaskRequest) -> Any:
        """Execute coder module."""
        if request.task_type == TaskType.REFACTOR:
            code = request.context.get('code', '')
            if hasattr(module, 'refactor'):
                return module.refactor(code, request.task)
        else:
            # Generate
            if hasattr(module, 'generate_code'):
                return module.generate_code(request.task)
            elif hasattr(module, 'generate_function'):
                return module.generate_function(request.task)
        
        raise AttributeError("Coder has no suitable method")
    
    def _execute_arbeiter(self, module: Any, request: TaskRequest) -> Any:
        """Execute arbeiter module."""
        tool_name = request.context.get('tool')
        tool_params = request.context.get('params', {})
        
        if hasattr(module, 'execute_tool'):
            return module.execute_tool(tool_name, tool_params)
        elif hasattr(module, 'execute'):
            return module.execute(tool_name, tool_params)
        
        raise AttributeError("Arbeiter has no execute method")
    
    def _handle_composite(self, request: TaskRequest) -> TaskResult:
        """
        Handle composite (multi-step) tasks.
        
        Args:
            request: Task request
            
        Returns:
            TaskResult
        """
        task_lower = request.task.lower()
        steps = []
        delegated_to = []
        results = {}
        
        # Determine required steps
        needs_analyze = any(kw in task_lower for kw in TaskClassifier.ANALYZE_KEYWORDS)
        needs_generate = any(kw in task_lower for kw in TaskClassifier.GENERATE_KEYWORDS)
        needs_refactor = any(kw in task_lower for kw in TaskClassifier.REFACTOR_KEYWORDS)
        
        # Step 1: Analyze if needed
        if needs_analyze and 'analyzer' in self._modules:
            try:
                analyze_result = self._execute_analyzer(
                    self._modules['analyzer'],
                    request
                )
                results['analyze'] = analyze_result
                delegated_to.append('analyzer')
                steps.append({
                    'module': 'analyzer',
                    'success': True,
                    'action': 'analyze'
                })
            except Exception as e:
                steps.append({
                    'module': 'analyzer',
                    'success': False,
                    'error': str(e)
                })
        
        # Step 2: Generate/Refactor if needed
        if (needs_generate or needs_refactor) and 'coder' in self._modules:
            try:
                coder_result = self._execute_coder(
                    self._modules['coder'],
                    request
                )
                results['coder'] = coder_result
                delegated_to.append('coder')
                steps.append({
                    'module': 'coder',
                    'success': True,
                    'action': 'generate' if needs_generate else 'refactor'
                })
            except Exception as e:
                steps.append({
                    'module': 'coder',
                    'success': False,
                    'error': str(e)
                })
        
        # If nothing specific, try to handle generically
        if not steps:
            return TaskResult(
                success=False,
                result=None,
                task_type=TaskType.COMPOSITE,
                error="Could not determine how to handle composite task"
            )
        
        # Aggregate results
        success = all(s.get('success', False) for s in steps)
        
        return TaskResult(
            success=success,
            result=results,
            task_type=TaskType.COMPOSITE,
            delegated_to=delegated_to,
            steps=steps
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get orchestration statistics."""
        return {
            **self._stats,
            'success_rate': (
                self._stats['successful_tasks'] / self._stats['total_tasks']
                if self._stats['total_tasks'] > 0 else 0
            ),
            'registered_modules': list(self._modules.keys()),
        }
    
    def classify_task(self, task: str) -> Dict[str, Any]:
        """
        Classify a task without executing.
        
        Uses LLM-based classification if enabled, otherwise keyword-based.
        
        Args:
            task: Task description
            
        Returns:
            Dict with task_type, target, and optional clarification info
        """
        # LLM-basierte Klassifikation wenn verfügbar
        if self._use_llm_classification and self._llm_classifier:
            try:
                llm_result = self._llm_classifier.classify(task)
                
                # Mapping TaskIntent → TaskType
                intent_to_type = {
                    'analyze': TaskType.ANALYZE,
                    'generate': TaskType.GENERATE,
                    'refactor': TaskType.REFACTOR,
                    'execute': TaskType.EXECUTE,
                    'dialog': TaskType.UNKNOWN,
                    'search': TaskType.EXECUTE,
                    'memory': TaskType.EXECUTE,
                    'unknown': TaskType.UNKNOWN,
                }
                
                # Mapping TargetModule → DelegationTarget
                target_to_delegation = {
                    'analyzer': DelegationTarget.ANALYZER,
                    'coder': DelegationTarget.CODER,
                    'arbeiter': DelegationTarget.ARBEITER,
                    'kontakt': DelegationTarget.KONTAKT,
                    'meister': DelegationTarget.SELF,
                }
                
                task_type = intent_to_type.get(
                    llm_result.intent.value, TaskType.UNKNOWN
                )
                target = target_to_delegation.get(
                    llm_result.target.value, DelegationTarget.SELF
                )
                
                result = {
                    'task_type': task_type.value,
                    'target': target.value,
                    'available': target.value in self._modules or target == DelegationTarget.SELF,
                    'confidence': llm_result.confidence,
                    'reasoning': llm_result.reasoning,
                    'llm_classification': True,
                }
                
                # Rückfrage-Informationen wenn nötig
                if llm_result.needs_clarification:
                    result['needs_clarification'] = True
                    result['clarification_options'] = llm_result.clarification_options
                    result['target'] = 'kontakt'  # Rückfrage immer über Kontakt
                
                # Tool-Empfehlungen
                if llm_result.requires_tools:
                    result['requires_tools'] = True
                    result['suggested_tools'] = llm_result.suggested_tools
                
                return result
                
            except Exception as e:
                self._logger.warning(f"LLM classification failed, using keyword fallback: {e}")
        
        # Fallback: Keyword-basierte Klassifikation
        task_type = self._classifier.classify(task)
        target = self._classifier.get_delegation_target(task_type)
        
        return {
            'task_type': task_type.value,
            'target': target.value,
            'available': target.value in self._modules or target == DelegationTarget.SELF,
            'llm_classification': False,
        }


# ═════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═════════════════════════════════════════════════════════════

__all__ = [
    'TaskType',
    'DelegationTarget',
    'TaskRequest',
    'TaskResult',
    'TaskClassifier',
    'WorkflowStep',
    'WorkflowEngine',
    'MeisterModul',
]
