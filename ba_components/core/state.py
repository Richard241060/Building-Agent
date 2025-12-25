"""
BA Core - State Management (Single Persistent Session)

Provides structured state management for the Building Agent:
- ApplicationState: Single persistent BA session (immerwährend)
- TaskContext: Isolated context per task (temporary, cleaned after completion)
- StateManager: Orchestrates state lifecycle

Key Design:
- ONE persistent session (no multi-session management)
- Task isolation for parallel processing
- Conversation history never expires
- Thread-safe for Gradio multi-tab usage

Usage:
    from ba_components.core.state import StateManager
    
    state_mgr = StateManager()
    app_state = state_mgr.get_application_state()
    task_ctx = state_mgr.create_task_context("Erstelle eine Datei")
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum
import threading
import uuid


class StateType(Enum):
    """Types of state in the system."""
    APPLICATION = "application"  # Single persistent session
    TASK = "task"                # Per-task context (temporary)
    PERSISTENT = "persistent"    # Long-term storage (via MemoryService)


class TaskStatus(Enum):
    """Status of a task."""
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ApplicationState:
    """
    Single persistent BA session state.
    
    This represents THE ONE BA session that never expires.
    All conversation history, preferences, and global context
    lives here.
    
    Attributes:
        session_id: Fixed session ID (always "ba_main_session")
        started_at: When BA was first started
        last_activity: Last user interaction
        conversation_history: Full conversation history (never cleared)
        current_module: Currently active module
        preferences: User preferences
        global_context: Cross-task context data
        metadata: Additional metadata
    """
    session_id: str = "ba_main_session"
    started_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    conversation_history: List[Dict[str, Any]] = field(default_factory=list)
    current_module: Optional[str] = None
    preferences: Dict[str, Any] = field(default_factory=dict)
    global_context: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_message(self, role: str, content: str, metadata: Optional[Dict] = None):
        """
        Add a message to conversation history.
        
        Args:
            role: Message role (user, assistant, system)
            content: Message content
            metadata: Additional metadata (module, task_id, etc.)
        """
        self.conversation_history.append({
            'role': role,
            'content': content,
            'timestamp': datetime.now().isoformat(),
            'metadata': metadata or {}
        })
        self.last_activity = datetime.now()
    
    def get_recent_messages(self, limit: int = 10) -> List[Dict]:
        """Get most recent messages."""
        return self.conversation_history[-limit:]
    
    def get_conversation_summary(self) -> Dict[str, Any]:
        """Get summary of conversation history."""
        if not self.conversation_history:
            return {
                'total_messages': 0,
                'user_messages': 0,
                'assistant_messages': 0,
            }
        
        user_msgs = sum(1 for m in self.conversation_history if m['role'] == 'user')
        assistant_msgs = sum(1 for m in self.conversation_history if m['role'] == 'assistant')
        
        return {
            'total_messages': len(self.conversation_history),
            'user_messages': user_msgs,
            'assistant_messages': assistant_msgs,
            'first_message': self.conversation_history[0]['timestamp'],
            'last_message': self.conversation_history[-1]['timestamp'],
        }
    
    def set_global_context(self, key: str, value: Any):
        """Set global context value (persists across tasks)."""
        self.global_context[key] = value
        self.last_activity = datetime.now()
    
    def get_global_context(self, key: str, default: Any = None) -> Any:
        """Get global context value."""
        return self.global_context.get(key, default)
    
    def update_activity(self):
        """Update last activity timestamp."""
        self.last_activity = datetime.now()
    
    def get_uptime(self) -> float:
        """Get BA uptime in seconds."""
        return (datetime.now() - self.started_at).total_seconds()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'session_id': self.session_id,
            'started_at': self.started_at.isoformat(),
            'last_activity': self.last_activity.isoformat(),
            'uptime_seconds': self.get_uptime(),
            'conversation_summary': self.get_conversation_summary(),
            'current_module': self.current_module,
            'preferences': self.preferences,
        }


@dataclass
class TaskContext:
    """
    Per-task context (isolated, temporary).
    
    Stores context and results for a single task.
    Created when task starts, cleared when task completes.
    
    Multiple tasks can run in parallel (different browser tabs),
    each with their own isolated TaskContext.
    
    Attributes:
        task_id: Unique task identifier
        query: Original user query
        started_at: Task start timestamp
        status: Current task status
        tool_results: Results from tool executions
        intermediate_data: Intermediate processing data
        current_step: Current processing step
        total_steps: Total expected steps
        module_outputs: Outputs from each module
        errors: Any errors encountered
    """
    task_id: str
    query: str
    started_at: datetime = field(default_factory=datetime.now)
    status: TaskStatus = TaskStatus.CREATED
    tool_results: List[Dict[str, Any]] = field(default_factory=list)
    intermediate_data: Dict[str, Any] = field(default_factory=dict)
    current_step: int = 0
    total_steps: int = 1
    module_outputs: Dict[str, Any] = field(default_factory=dict)
    errors: List[Dict[str, Any]] = field(default_factory=list)
    
    def mark_running(self):
        """Mark task as running."""
        self.status = TaskStatus.RUNNING
    
    def mark_completed(self):
        """Mark task as completed."""
        self.status = TaskStatus.COMPLETED
    
    def mark_failed(self, error: str):
        """Mark task as failed."""
        self.status = TaskStatus.FAILED
        self.add_error(error)
    
    def add_tool_result(self, tool_id: str, result: Dict[str, Any]):
        """Add a tool execution result."""
        self.tool_results.append({
            'tool_id': tool_id,
            'result': result,
            'timestamp': datetime.now().isoformat()
        })
    
    def set_data(self, key: str, value: Any):
        """Set intermediate data."""
        self.intermediate_data[key] = value
    
    def get_data(self, key: str, default: Any = None) -> Any:
        """Get intermediate data."""
        return self.intermediate_data.get(key, default)
    
    def set_module_output(self, module: str, output: Any):
        """Set output from a module."""
        self.module_outputs[module] = output
    
    def add_error(self, error: str, context: Optional[Dict] = None):
        """Record an error."""
        self.errors.append({
            'error': error,
            'context': context or {},
            'timestamp': datetime.now().isoformat()
        })
    
    def advance_step(self):
        """Advance to next step."""
        self.current_step += 1
    
    def get_duration(self) -> float:
        """Get task duration in seconds."""
        return (datetime.now() - self.started_at).total_seconds()
    
    def has_errors(self) -> bool:
        """Check if any errors occurred."""
        return len(self.errors) > 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'task_id': self.task_id,
            'query': self.query,
            'started_at': self.started_at.isoformat(),
            'status': self.status.value,
            'duration': self.get_duration(),
            'current_step': self.current_step,
            'total_steps': self.total_steps,
            'tool_results_count': len(self.tool_results),
            'has_errors': self.has_errors(),
        }


class StateManager:
    """
    Manages BA state (single session + multiple task contexts).
    
    Thread-safe management of:
    - ONE persistent ApplicationState (never expires)
    - Multiple TaskContexts (one per active task)
    
    Design:
    - ApplicationState is created once at startup
    - TaskContexts are created per user query
    - TaskContexts are cleaned up after completion
    - Thread-safe for Gradio multi-tab usage
    
    Example:
        >>> state_mgr = StateManager()
        >>> 
        >>> # Get the single persistent session
        >>> app_state = state_mgr.get_application_state()
        >>> app_state.add_message("user", "Hallo!")
        >>> 
        >>> # Create task context
        >>> task_ctx = state_mgr.create_task_context("Erstelle Datei")
        >>> task_ctx.mark_running()
        >>> task_ctx.add_tool_result("create_file", {"success": True})
        >>> task_ctx.mark_completed()
        >>> 
        >>> # Clear after task
        >>> state_mgr.clear_task_context(task_ctx.task_id)
    """
    
    def __init__(self):
        """Initialize state manager."""
        self._app_state: Optional[ApplicationState] = None
        self._task_contexts: Dict[str, TaskContext] = {}
        self._lock = threading.RLock()
        
        # Create single persistent application state
        self._initialize_application_state()
    
    # ═══════════════════════════════════════════
    # APPLICATION STATE (SINGLETON)
    # ═══════════════════════════════════════════
    
    def _initialize_application_state(self):
        """Initialize the single persistent application state."""
        with self._lock:
            if self._app_state is None:
                self._app_state = ApplicationState()
    
    def get_application_state(self) -> ApplicationState:
        """
        Get the single persistent application state.
        
        This is THE ONE BA session that persists across all interactions.
        
        Returns:
            ApplicationState instance
        """
        with self._lock:
            if self._app_state is None:
                self._initialize_application_state()
            
            self._app_state.update_activity()
            return self._app_state
    
    def reset_application_state(self):
        """
        Reset application state (clear all conversation history).
        
        WARNING: This clears all conversation history!
        Use only for testing or explicit user request.
        """
        with self._lock:
            self._app_state = ApplicationState()
    
    # ═══════════════════════════════════════════
    # TASK CONTEXTS (MULTIPLE, TEMPORARY)
    # ═══════════════════════════════════════════
    
    def create_task_context(
        self, 
        query: str,
        task_id: Optional[str] = None
    ) -> TaskContext:
        """
        Create task context for a new task.
        
        Args:
            query: The user query being processed
            task_id: Unique task ID (auto-generated if None)
            
        Returns:
            New TaskContext
        """
        with self._lock:
            if task_id is None:
                task_id = f"task_{uuid.uuid4().hex[:8]}"
            
            context = TaskContext(task_id=task_id, query=query)
            self._task_contexts[task_id] = context
            
            # Update application state activity
            if self._app_state:
                self._app_state.update_activity()
            
            return context
    
    def get_task_context(self, task_id: str) -> Optional[TaskContext]:
        """
        Get task context for a task.
        
        Args:
            task_id: Task identifier
            
        Returns:
            TaskContext or None if not found
        """
        with self._lock:
            return self._task_contexts.get(task_id)
    
    def clear_task_context(self, task_id: str) -> bool:
        """
        Clear task context after task completion.
        
        Args:
            task_id: Task to clear
            
        Returns:
            True if cleared, False if not found
        """
        with self._lock:
            if task_id in self._task_contexts:
                del self._task_contexts[task_id]
                return True
            return False
    
    def get_active_tasks(self) -> List[str]:
        """Get list of active task IDs."""
        with self._lock:
            return list(self._task_contexts.keys())
    
    def cleanup_completed_tasks(self) -> int:
        """
        Clean up completed/failed task contexts.
        
        Returns:
            Number of tasks cleaned up
        """
        with self._lock:
            to_remove = [
                task_id for task_id, ctx in self._task_contexts.items()
                if ctx.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED)
            ]
            
            for task_id in to_remove:
                del self._task_contexts[task_id]
            
            return len(to_remove)
    
    # ═══════════════════════════════════════════
    # UTILITY
    # ═══════════════════════════════════════════
    
    def get_stats(self) -> Dict[str, Any]:
        """Get state manager statistics."""
        with self._lock:
            app_state = self.get_application_state()
            
            return {
                'session_id': app_state.session_id,
                'uptime_seconds': app_state.get_uptime(),
                'total_messages': len(app_state.conversation_history),
                'active_tasks': len(self._task_contexts),
                'task_ids': list(self._task_contexts.keys()),
                'last_activity': app_state.last_activity.isoformat(),
            }
    
    def clear_all(self):
        """
        Clear all state (application + tasks).
        
        WARNING: This clears all conversation history!
        Use only for testing or explicit reset.
        """
        with self._lock:
            self._app_state = ApplicationState()
            self._task_contexts.clear()


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    'StateType',
    'TaskStatus',
    'ApplicationState',
    'TaskContext',
    'StateManager',
]
