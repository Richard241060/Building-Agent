"""
BA Modules - Arbeiter (Worker)

The Arbeiter module is responsible for tool execution and management.
It handles:
- Tool discovery and loading
- Tool execution with error handling
- Result processing and validation
- Memory integration for tool results
- Performance tracking

Design:
- Uses Foundation services (Config, Logging, State, Error Handling)
- Thread-safe tool execution
- Automatic retry on transient errors
- Caches tool results when appropriate

Usage:
    from ba_components.modules import ArbeiterModul
    
    arbeiter = ArbeiterModul(config, logger, state_manager, memory)
    result = arbeiter.execute_tool('create_file', {
        'path': 'test.txt',
        'content': 'Hello World'
    }, task_id='task_123')
"""

from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
import logging
import asyncio
from pathlib import Path

from ba_components.core import (
    Config,
    BALogger,
    StateManager,
    TaskContext,
    RecoverableError,
    NonRecoverableError,
    ToolError,
    ToolNotFoundError,
    ToolExecutionError,
    ErrorHandler,
    PerformanceTracker,
    MemoryCache,
)


# ═════════════════════════════════════════════════════════════
# TOOL DEFINITIONS
# ═════════════════════════════════════════════════════════════

@dataclass
class ToolDefinition:
    """Definition of a tool that can be executed."""
    id: str
    name: str
    description: str
    parameters: Dict[str, Any]
    handler: Callable
    category: str = "general"
    cacheable: bool = False
    cache_ttl: int = 300
    timeout: int = 30
    retry_on_failure: bool = True
    max_retries: int = 3


@dataclass
class ToolResult:
    """Result of a tool execution."""
    tool_id: str
    success: bool
    output: Any = None
    error: Optional[str] = None
    duration: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    cached: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'tool_id': self.tool_id,
            'success': self.success,
            'output': self.output,
            'error': self.error,
            'duration': self.duration,
            'timestamp': self.timestamp.isoformat(),
            'cached': self.cached,
            'metadata': self.metadata,
        }


# ═════════════════════════════════════════════════════════════
# TOOL REGISTRY
# ═════════════════════════════════════════════════════════════

class ToolRegistry:
    """
    Registry for available tools.
    
    Manages tool definitions and provides lookup functionality.
    Thread-safe.
    """
    
    def __init__(self, logger: BALogger):
        """
        Initialize tool registry.
        
        Args:
            logger: Logger instance
        """
        self._tools: Dict[str, ToolDefinition] = {}
        self._logger = logger
    
    def register(self, tool: ToolDefinition):
        """
        Register a tool.
        
        Args:
            tool: Tool definition
        """
        self._tools[tool.id] = tool
        self._logger.info(f"Registered tool: {tool.id}", extra={'category': tool.category})
    
    def get(self, tool_id: str) -> ToolDefinition:
        """
        Get tool definition.
        
        Args:
            tool_id: Tool identifier
            
        Returns:
            Tool definition
            
        Raises:
            ToolNotFoundError: If tool not found
        """
        if tool_id not in self._tools:
            raise ToolNotFoundError(f"Tool not found: {tool_id}")
        return self._tools[tool_id]
    
    def list_tools(self, category: Optional[str] = None) -> List[ToolDefinition]:
        """
        List available tools.
        
        Args:
            category: Optional category filter
            
        Returns:
            List of tool definitions
        """
        tools = list(self._tools.values())
        if category:
            tools = [t for t in tools if t.category == category]
        return tools
    
    def has(self, tool_id: str) -> bool:
        """Check if tool exists."""
        return tool_id in self._tools


# ═════════════════════════════════════════════════════════════
# ARBEITER MODULE
# ═════════════════════════════════════════════════════════════

class ArbeiterModul:
    """
    Worker module for tool execution.
    
    Responsibilities:
    - Execute tools with error handling
    - Cache tool results when appropriate
    - Track performance metrics
    - Store results in memory
    
    Example:
        >>> arbeiter = ArbeiterModul(config, logger, state_mgr)
        >>> result = arbeiter.execute_tool(
        ...     'create_file',
        ...     {'path': 'test.txt', 'content': 'Hello'},
        ...     task_id='task_123'
        ... )
        >>> print(result.success, result.output)
    """
    
    def __init__(
        self,
        config: Config,
        logger: BALogger,
        state_manager: StateManager,
        cache: Optional[MemoryCache] = None,
        performance_tracker: Optional[PerformanceTracker] = None
    ):
        """
        Initialize Arbeiter module.
        
        Args:
            config: Configuration
            logger: Logger instance
            state_manager: State manager
            cache: Optional cache for tool results
            performance_tracker: Optional performance tracker
        """
        self._config = config
        self._logger = logger.with_context(module='arbeiter')
        self._state = state_manager
        self._cache = cache or MemoryCache(max_size=100, default_ttl=300)
        self._perf = performance_tracker or PerformanceTracker()
        
        # Tool registry
        self._registry = ToolRegistry(self._logger)
        
        # Tool configuration
        self._timeout = config.get_int('tools.timeout', 30)
        self._max_retries = config.get_int('tools.max_retries', 3)
        
        # Statistics
        self._stats = {
            'total_executions': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'cache_hits': 0,
        }
        
        self._logger.info("Arbeiter module initialized")
    
    def register_tool(self, tool: ToolDefinition):
        """
        Register a tool for execution.
        
        Args:
            tool: Tool definition
        """
        self._registry.register(tool)
    
    def execute_tool(
        self,
        tool_id: str,
        parameters: Dict[str, Any],
        task_id: Optional[str] = None,
        use_cache: bool = True
    ) -> ToolResult:
        """
        Execute a tool.
        
        Args:
            tool_id: Tool identifier
            parameters: Tool parameters
            task_id: Optional task ID for context
            use_cache: Whether to use cached results
            
        Returns:
            Tool execution result
        """
        self._stats['total_executions'] += 1
        
        # Get tool definition
        tool = self._registry.get(tool_id)
        
        # Check cache
        if use_cache and tool.cacheable:
            cache_key = self._make_cache_key(tool_id, parameters)
            cached_result = self._cache.get(cache_key)
            if cached_result:
                self._stats['cache_hits'] += 1
                self._logger.info(
                    f"Cache hit for tool: {tool_id}",
                    extra={'tool_id': tool_id, 'cached': True}
                )
                cached_result.cached = True
                return cached_result
        
        # Execute with retry
        result = self._execute_with_retry(tool, parameters, task_id)
        
        # Cache if successful and cacheable
        if result.success and tool.cacheable:
            cache_key = self._make_cache_key(tool_id, parameters)
            self._cache.set(cache_key, result, ttl=tool.cache_ttl)
        
        # Update stats
        if result.success:
            self._stats['successful_executions'] += 1
        else:
            self._stats['failed_executions'] += 1
        
        # Store in task context if task_id provided
        if task_id:
            task_ctx = self._state.get_task_context(task_id)
            if task_ctx:
                task_ctx.add_tool_result(tool_id, result.to_dict())
        
        return result
    
    def _execute_with_retry(
        self,
        tool: ToolDefinition,
        parameters: Dict[str, Any],
        task_id: Optional[str]
    ) -> ToolResult:
        """
        Execute tool with retry logic.
        
        Args:
            tool: Tool definition
            parameters: Tool parameters
            task_id: Optional task ID
            
        Returns:
            Tool result
        """
        last_error = None
        retries = tool.max_retries if tool.retry_on_failure else 1
        
        for attempt in range(retries):
            try:
                with self._perf.measure(f"tool_{tool.id}"):
                    result = self._execute_tool_internal(tool, parameters, task_id)
                    return result
            
            except RecoverableError as e:
                last_error = e
                if attempt < retries - 1:
                    self._logger.warning(
                        f"Tool {tool.id} failed (attempt {attempt + 1}/{retries}), retrying...",
                        extra={'tool_id': tool.id, 'attempt': attempt + 1, 'error': str(e)}
                    )
                    import time
                    time.sleep(e.retry_after * (attempt + 1))
                else:
                    self._logger.error(
                        f"Tool {tool.id} failed after {retries} attempts",
                        extra={'tool_id': tool.id, 'error': str(e)}
                    )
            
            except NonRecoverableError as e:
                last_error = e
                self._logger.error(
                    f"Tool {tool.id} failed with non-recoverable error",
                    extra={'tool_id': tool.id, 'error': str(e)}
                )
                break
            
            except Exception as e:
                last_error = e
                self._logger.error(
                    f"Tool {tool.id} failed with unexpected error",
                    extra={'tool_id': tool.id, 'error': str(e)}
                )
                break
        
        # Return failure result
        return ToolResult(
            tool_id=tool.id,
            success=False,
            error=str(last_error),
            duration=0.0
        )
    
    def _execute_tool_internal(
        self,
        tool: ToolDefinition,
        parameters: Dict[str, Any],
        task_id: Optional[str]
    ) -> ToolResult:
        """
        Internal tool execution.
        
        Args:
            tool: Tool definition
            parameters: Tool parameters
            task_id: Optional task ID
            
        Returns:
            Tool result
        """
        start_time = datetime.now()
        
        try:
            # Execute tool handler
            output = tool.handler(**parameters)
            
            # Calculate duration
            duration = (datetime.now() - start_time).total_seconds()
            
            # Create result
            result = ToolResult(
                tool_id=tool.id,
                success=True,
                output=output,
                duration=duration,
                metadata={'task_id': task_id} if task_id else {}
            )
            
            self._logger.info(
                f"Tool executed successfully: {tool.id}",
                extra={
                    'tool_id': tool.id,
                    'duration': round(duration, 3),
                    'task_id': task_id
                }
            )
            
            return result
        
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            
            self._logger.error(
                f"Tool execution failed: {tool.id}",
                extra={
                    'tool_id': tool.id,
                    'duration': round(duration, 3),
                    'error': str(e)
                }
            )
            
            raise ToolExecutionError(f"Tool {tool.id} failed: {e}")
    
    def _make_cache_key(self, tool_id: str, parameters: Dict[str, Any]) -> str:
        """
        Generate cache key for tool execution.
        
        Args:
            tool_id: Tool identifier
            parameters: Tool parameters
            
        Returns:
            Cache key
        """
        import hashlib
        import json
        
        # Sort parameters for consistent hashing
        param_str = json.dumps(parameters, sort_keys=True)
        param_hash = hashlib.md5(param_str.encode()).hexdigest()
        
        return f"tool:{tool_id}:{param_hash}"
    
    def get_stats(self) -> Dict[str, Any]:
        """Get execution statistics."""
        cache_stats = self._cache.get_stats()
        
        return {
            **self._stats,
            'cache_hit_rate': (
                self._stats['cache_hits'] / self._stats['total_executions']
                if self._stats['total_executions'] > 0 else 0
            ),
            'cache_stats': cache_stats,
            'registered_tools': len(self._registry._tools),
        }
    
    def list_tools(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List available tools.
        
        Args:
            category: Optional category filter
            
        Returns:
            List of tool information
        """
        tools = self._registry.list_tools(category)
        return [
            {
                'id': t.id,
                'name': t.name,
                'description': t.description,
                'category': t.category,
                'cacheable': t.cacheable,
            }
            for t in tools
        ]


# ============================================================
# EXAMPLE TOOLS
# ============================================================

def create_example_tools() -> List[ToolDefinition]:
    """Create example tool definitions for testing."""
    
    def echo_tool(message: str) -> str:
        """Echo the input message."""
        return f"Echo: {message}"
    
    def add_tool(a: int, b: int) -> int:
        """Add two numbers."""
        return a + b
    
    def create_file_tool(path: str, content: str) -> Dict[str, Any]:
        """Create a file."""
        file_path = Path(path)
        file_path.write_text(content, encoding='utf-8')
        return {
            'path': str(file_path),
            'size': len(content),
            'created': True
        }
    
    return [
        ToolDefinition(
            id='echo',
            name='Echo Tool',
            description='Echoes the input message',
            parameters={'message': str},
            handler=echo_tool,
            category='utility',
            cacheable=True,
            cache_ttl=60
        ),
        ToolDefinition(
            id='add',
            name='Add Numbers',
            description='Adds two numbers',
            parameters={'a': int, 'b': int},
            handler=add_tool,
            category='math',
            cacheable=True,
            cache_ttl=300
        ),
        ToolDefinition(
            id='create_file',
            name='Create File',
            description='Creates a text file',
            parameters={'path': str, 'content': str},
            handler=create_file_tool,
            category='filesystem',
            cacheable=False
        ),
    ]


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    'ToolDefinition',
    'ToolResult',
    'ToolRegistry',
    'ArbeiterModul',
    'create_example_tools',
]
