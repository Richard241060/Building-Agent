"""
BA Components - Exception Hierarchy

Provides structured exception handling for BA components.

Exception Categories:
- BAException: Base exception for all BA errors
- RecoverableError: Errors that can be handled gracefully
- NonRecoverableError: Fatal errors requiring system intervention

Usage:
    from ba_components.exceptions import ToolNotFoundError
    
    if tool_name not in tools:
        raise ToolNotFoundError(f"Tool '{tool_name}' not found")
"""

# ============================================================
# BASE EXCEPTIONS
# ============================================================

class BAException(Exception):
    """
    Base exception for all BA components.
    
    All BA-specific exceptions should inherit from this.
    """
    pass


class RecoverableError(BAException):
    """
    Recoverable error - system can continue with fallback.
    
    Examples:
    - Tool not found → use alternative tool
    - API rate limit → use local model
    - File not found → create default
    
    When caught, system should:
    1. Log the error
    2. Attempt fallback strategy
    3. Continue operation
    
    Attributes:
        retry_after: Seconds to wait before retry (default: 1.0)
    """
    
    def __init__(self, message: str, retry_after: float = 1.0):
        super().__init__(message)
        self.retry_after = retry_after


class TransientError(RecoverableError):
    """
    Temporary error - will likely succeed on retry.
    
    Examples:
    - Network timeout
    - Service temporarily unavailable
    - Rate limit (short-term)
    
    When caught, system should:
    1. Wait for retry_after seconds
    2. Retry the operation
    3. Use exponential backoff
    """
    pass


class NonRecoverableError(BAException):
    """
    Non-recoverable error - system cannot continue.
    
    Examples:
    - Configuration missing
    - Database corrupted
    - Critical service unavailable
    
    When caught, system should:
    1. Log the error
    2. Clean up resources
    3. Fail gracefully
    """
    pass


# ============================================================
# TOOL SYSTEM EXCEPTIONS
# ============================================================

class ToolError(RecoverableError):
    """Base exception for tool-related errors."""
    pass


class ToolNotFoundError(ToolError):
    """
    Tool not found in registry.
    
    Raised when attempting to access a tool that doesn't exist.
    System should try alternative tools or fallback to API.
    """
    pass


class ToolExecutionError(ToolError):
    """
    Tool execution failed.
    
    Raised when a tool exists but execution fails.
    System should retry or use fallback.
    """
    pass


class ToolLoadingError(ToolError):
    """
    Tool loading failed during initialization.
    
    Raised when a tool cannot be loaded from features directory.
    System should continue without this tool.
    """
    pass


class ToolTimeoutError(ToolError):
    """
    Tool execution exceeded timeout.
    
    Raised when tool takes too long to execute.
    System should cancel and try faster alternative.
    """
    pass


# ============================================================
# MEMORY SYSTEM EXCEPTIONS
# ============================================================

class MemoryError(RecoverableError):
    """Base exception for memory-related errors."""
    pass


class MemoryStorageError(MemoryError):
    """
    Memory storage operation failed.
    
    Raised when storing/retrieving from memory fails.
    System should continue without memory storage.
    """
    pass


class MemorySearchError(MemoryError):
    """
    Memory search operation failed.
    
    Raised when semantic search fails.
    System should continue without memory retrieval.
    """
    pass


# ============================================================
# MODULE EXCEPTIONS
# ============================================================

class ModuleError(RecoverableError):
    """Base exception for module-related errors."""
    pass


class ModuleInitializationError(ModuleError):
    """
    Module initialization failed.
    
    Raised when a module (Kontakt, Coder, etc.) fails to initialize.
    System should continue with degraded functionality.
    """
    pass


class ModuleExecutionError(ModuleError):
    """
    Module execution failed.
    
    Raised when a module fails during execution.
    System should log error and return error response.
    """
    pass


# ============================================================
# ORCHESTRATION EXCEPTIONS
# ============================================================

class OrchestrationError(RecoverableError):
    """Base exception for orchestration-related errors."""
    pass


class RoutingError(OrchestrationError):
    """
    Query routing failed.
    
    Raised when MeisterBridge cannot route query.
    System should use default routing strategy.
    """
    pass


class ModelLoadingError(OrchestrationError):
    """
    Model loading failed.
    
    Raised when Ollama model cannot be loaded.
    System should try alternative model or cloud API.
    """
    pass


# ============================================================
# API EXCEPTIONS
# ============================================================

class APIError(RecoverableError):
    """Base exception for API-related errors."""
    pass


class APIRateLimitError(APIError):
    """
    API rate limit exceeded.
    
    Raised when hitting rate limits (Claude, Groq, etc.).
    System should wait or use alternative API.
    """
    pass


class APITimeoutError(APIError):
    """
    API request timed out.
    
    Raised when API takes too long to respond.
    System should retry or use local model.
    """
    pass


class APIAuthenticationError(APIError):
    """
    API authentication failed.
    
    Raised when API key is invalid or missing.
    System should inform user and use alternative.
    """
    pass


# ============================================================
# CONFIGURATION EXCEPTIONS
# ============================================================

class ConfigurationError(NonRecoverableError):
    """
    Critical configuration error.
    
    Raised when essential configuration is missing or invalid.
    System cannot continue without proper configuration.
    """
    pass


class EnvironmentError(NonRecoverableError):
    """
    Critical environment error.
    
    Raised when essential environment setup is missing.
    System cannot continue without proper environment.
    """
    pass


# ============================================================
# STORAGE EXCEPTIONS
# ============================================================

class StorageError(RecoverableError):
    """Base exception for storage-related errors."""
    pass


class DatabaseError(StorageError):
    """
    Database operation failed.
    
    Raised when database operations fail.
    System should continue without persistence.
    """
    pass


class FileSystemError(StorageError):
    """
    File system operation failed.
    
    Raised when file operations fail.
    System should retry or skip operation.
    """
    pass


# ============================================================
# ERROR HANDLER
# ============================================================

import asyncio
import logging
from typing import Dict, Any, Callable, TypeVar, Optional

logger = logging.getLogger(__name__)

T = TypeVar('T')


class ErrorHandler:
    """
    Zentraler Error Handler mit Retry-Logik.
    
    Provides:
    - Unified error handling across all modules
    - Automatic retry for recoverable errors
    - Logging and categorization
    
    Example:
        >>> result = await ErrorHandler.with_retry(api_call, max_retries=3)
    """
    
    MAX_RETRIES = 3
    
    @staticmethod
    def handle(error: Exception, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Handle exception and return structured result.
        
        Args:
            error: The exception to handle
            context: Optional context information
            
        Returns:
            Dict with recoverable flag, message, and suggested action
        """
        context = context or {}
        category = get_error_category(error)
        
        if isinstance(error, TransientError):
            logger.warning(f"[{category}] Transient error: {error}")
            return {
                'recoverable': True,
                'transient': True,
                'retry_after': error.retry_after,
                'message': str(error),
                'category': category,
                'action': 'retry'
            }
        
        if isinstance(error, RecoverableError):
            logger.warning(f"[{category}] Recoverable error: {error}")
            return {
                'recoverable': True,
                'transient': False,
                'retry_after': error.retry_after,
                'message': str(error),
                'category': category,
                'action': 'fallback'
            }
        
        if isinstance(error, NonRecoverableError):
            logger.error(f"[{category}] Non-recoverable error: {error}")
            return {
                'recoverable': False,
                'message': str(error),
                'category': category,
                'action': 'fail'
            }
        
        # Unbekannte Fehler
        logger.exception(f"[unknown] Unexpected error: {error}")
        return {
            'recoverable': False,
            'message': f'Interner Fehler: {str(error)}',
            'category': 'unknown_error',
            'action': 'log_and_fail'
        }
    
    @staticmethod
    async def with_retry_async(
        func: Callable[..., T],
        *args,
        max_retries: int = 3,
        **kwargs
    ) -> T:
        """
        Execute async function with retry logic.
        
        Args:
            func: Async function to execute
            *args: Positional arguments
            max_retries: Maximum retry attempts
            **kwargs: Keyword arguments
            
        Returns:
            Function result
            
        Raises:
            Last exception if all retries fail
        """
        last_error = None
        
        for attempt in range(max_retries):
            try:
                return await func(*args, **kwargs)
            except TransientError as e:
                last_error = e
                wait_time = e.retry_after * (attempt + 1)  # Exponential backoff
                logger.warning(f"Retry {attempt + 1}/{max_retries} after {wait_time}s: {e}")
                await asyncio.sleep(wait_time)
            except RecoverableError as e:
                last_error = e
                wait_time = e.retry_after
                logger.warning(f"Retry {attempt + 1}/{max_retries} after {wait_time}s: {e}")
                await asyncio.sleep(wait_time)
            except NonRecoverableError:
                raise
        
        raise last_error
    
    @staticmethod
    def with_retry_sync(
        func: Callable[..., T],
        *args,
        max_retries: int = 3,
        **kwargs
    ) -> T:
        """
        Execute sync function with retry logic.
        
        Args:
            func: Sync function to execute
            *args: Positional arguments
            max_retries: Maximum retry attempts
            **kwargs: Keyword arguments
            
        Returns:
            Function result
            
        Raises:
            Last exception if all retries fail
        """
        import time
        last_error = None
        
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except TransientError as e:
                last_error = e
                wait_time = e.retry_after * (attempt + 1)
                logger.warning(f"Retry {attempt + 1}/{max_retries} after {wait_time}s: {e}")
                time.sleep(wait_time)
            except RecoverableError as e:
                last_error = e
                wait_time = e.retry_after
                logger.warning(f"Retry {attempt + 1}/{max_retries} after {wait_time}s: {e}")
                time.sleep(wait_time)
            except NonRecoverableError:
                raise
        
        raise last_error


# ============================================================
# EXCEPTION HELPERS
# ============================================================

def is_recoverable(exception: Exception) -> bool:
    """
    Check if exception is recoverable.
    
    Args:
        exception: Exception to check
        
    Returns:
        True if exception is recoverable, False otherwise
        
    Example:
        >>> try:
        ...     raise ToolNotFoundError("Tool not found")
        ... except Exception as e:
        ...     if is_recoverable(e):
        ...         print("Can recover!")
    """
    return isinstance(exception, RecoverableError)


def get_error_category(exception: Exception) -> str:
    """
    Get error category for logging.
    
    Args:
        exception: Exception to categorize
        
    Returns:
        Error category as string
        
    Example:
        >>> e = ToolNotFoundError("Tool not found")
        >>> get_error_category(e)
        'tool_error'
    """
    if isinstance(exception, ToolError):
        return 'tool_error'
    elif isinstance(exception, MemoryError):
        return 'memory_error'
    elif isinstance(exception, ModuleError):
        return 'module_error'
    elif isinstance(exception, OrchestrationError):
        return 'orchestration_error'
    elif isinstance(exception, APIError):
        return 'api_error'
    elif isinstance(exception, StorageError):
        return 'storage_error'
    elif isinstance(exception, (ConfigurationError, EnvironmentError)):
        return 'configuration_error'
    elif isinstance(exception, BAException):
        return 'ba_error'
    else:
        return 'unknown_error'


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    # Base
    'BAException',
    'RecoverableError',
    'NonRecoverableError',
    'TransientError',
    
    # Error Handler
    'ErrorHandler',
    
    # Tool System
    'ToolError',
    'ToolNotFoundError',
    'ToolExecutionError',
    'ToolLoadingError',
    'ToolTimeoutError',
    
    # Memory System
    'MemoryError',
    'MemoryStorageError',
    'MemorySearchError',
    
    # Modules
    'ModuleError',
    'ModuleInitializationError',
    'ModuleExecutionError',
    
    # Orchestration
    'OrchestrationError',
    'RoutingError',
    'ModelLoadingError',
    
    # API
    'APIError',
    'APIRateLimitError',
    'APITimeoutError',
    'APIAuthenticationError',
    
    # Configuration
    'ConfigurationError',
    'EnvironmentError',
    
    # Storage
    'StorageError',
    'DatabaseError',
    'FileSystemError',
    
    # Helpers
    'is_recoverable',
    'get_error_category',
]
