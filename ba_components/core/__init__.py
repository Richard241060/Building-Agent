"""
BA Core - Foundation Components

This package provides the foundational infrastructure for the Building Agent:

- exceptions: Unified error hierarchy and ErrorHandler
- threading: Thread-safe patterns (Singleton, Registry)
- lifecycle: Component initialization and shutdown management
- state: State management (Single persistent session + task contexts)
- resources: Resource management (Context managers, pools, tracking)
- config: Configuration management (YAML, environment overrides)
- logging: Structured logging and observability
- caching: Multi-level caching with TTL
- di: Dependency injection (Service container, AppFactory)

Usage:
    from ba_components.core import (
        # Exceptions
        BAException, RecoverableError, TransientError, ErrorHandler,
        # Threading
        ThreadSafeSingleton, ThreadSafeRegistry,
        # Lifecycle
        LifecycleManager, InitPhase,
        # State
        StateManager, ApplicationState, TaskContext,
        # Resources
        ManagedResource, ResourcePool, managed,
        # Config
        Config, get_config,
        # Logging
        setup_logging, get_logger,
        # Caching
        MemoryCache, cached,
        # DI
        AppFactory, get_container,
    )
"""

# Import from parent exceptions (already exists)
from ba_components.exceptions import (
    # Base
    BAException,
    RecoverableError,
    NonRecoverableError,
    TransientError,
    # Error Handler
    ErrorHandler,
    # Tool System
    ToolError,
    ToolNotFoundError,
    ToolExecutionError,
    ToolLoadingError,
    ToolTimeoutError,
    # Memory System
    MemoryError,
    MemoryStorageError,
    MemorySearchError,
    # Modules
    ModuleError,
    ModuleInitializationError,
    ModuleExecutionError,
    # Orchestration
    OrchestrationError,
    RoutingError,
    ModelLoadingError,
    # API
    APIError,
    APIRateLimitError,
    APITimeoutError,
    APIAuthenticationError,
    # Configuration
    ConfigurationError,
    # Storage
    StorageError,
    DatabaseError,
    FileSystemError,
    # Helpers
    is_recoverable,
    get_error_category,
)

# Import from local modules
from .threading import (
    ThreadSafeSingleton,
    ThreadSafeRegistry,
    ThreadSafeCounter,
)

from .lifecycle import (
    InitPhase,
    LifecycleManager,
    InitializationError,
    ShutdownError,
)

from .state import (
    StateType,
    TaskStatus,
    ApplicationState,
    TaskContext,
    StateManager,
)

from .resources import (
    ManagedResource,
    ResourcePool,
    PooledResource,
    ResourceTracker,
    managed,
    get_global_tracker,
)

from .config import (
    Config,
    ConfigSource,
    ConfigManager,
    get_config,
    set_config,
)

from .logging import (
    StructuredFormatter,
    SimpleFormatter,
    BALogger,
    LoggingConfig,
    setup_logging,
    get_logger,
    PerformanceMetric,
    PerformanceTracker,
    get_performance_tracker,
)

from .caching import (
    CacheEntry,
    MemoryCache,
    CacheManager,
    cached,
    get_global_cache,
)

from .di import (
    ServiceDescriptor,
    ServiceContainer,
    BAApplication,
    AppFactory,
    get_container,
    set_container,
)

from .version import (
    BA_VERSION,
    BA_VERSION_DATE,
    Version,
    CompatibilityLevel,
    CompatibilityResult,
    CompatibilityChecker,
    Migration,
    MigrationManager,
    is_compatible,
    get_ba_version,
    check_minimum_version,
)

# Version
__version__ = BA_VERSION

# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    # Version
    '__version__',
    
    # Exceptions (Base)
    'BAException',
    'RecoverableError',
    'NonRecoverableError',
    'TransientError',
    'ErrorHandler',
    
    # Exceptions (Specific)
    'ToolError',
    'ToolNotFoundError',
    'ToolExecutionError',
    'ToolLoadingError',
    'ToolTimeoutError',
    'MemoryError',
    'MemoryStorageError',
    'MemorySearchError',
    'ModuleError',
    'ModuleInitializationError',
    'ModuleExecutionError',
    'OrchestrationError',
    'RoutingError',
    'ModelLoadingError',
    'APIError',
    'APIRateLimitError',
    'APITimeoutError',
    'APIAuthenticationError',
    'ConfigurationError',
    'StorageError',
    'DatabaseError',
    'FileSystemError',
    
    # Exception Helpers
    'is_recoverable',
    'get_error_category',
    
    # Threading (P0.4)
    'ThreadSafeSingleton',
    'ThreadSafeRegistry',
    'ThreadSafeCounter',
    
    # Lifecycle (P0.2)
    'InitPhase',
    'LifecycleManager',
    'InitializationError',
    'ShutdownError',
    
    # State (P0.3 - Single Persistent Session)
    'StateType',
    'TaskStatus',
    'ApplicationState',
    'TaskContext',
    'StateManager',
    
    # Resources (P0.5)
    'ManagedResource',
    'ResourcePool',
    'PooledResource',
    'ResourceTracker',
    'managed',
    'get_global_tracker',
    
    # Config (P0.6)
    'Config',
    'ConfigSource',
    'ConfigManager',
    'get_config',
    'set_config',
    
    # Logging (P0.7)
    'StructuredFormatter',
    'SimpleFormatter',
    'BALogger',
    'LoggingConfig',
    'setup_logging',
    'get_logger',
    'PerformanceMetric',
    'PerformanceTracker',
    'get_performance_tracker',
    
    # Caching (P0.8)
    'CacheEntry',
    'MemoryCache',
    'CacheManager',
    'cached',
    'get_global_cache',
    
    # Dependency Injection (P0.9)
    'ServiceDescriptor',
    'ServiceContainer',
    'BAApplication',
    'AppFactory',
    'get_container',
    'set_container',
    
    # Versioning (P0.10)
    'BA_VERSION',
    'BA_VERSION_DATE',
    'Version',
    'CompatibilityLevel',
    'CompatibilityResult',
    'CompatibilityChecker',
    'Migration',
    'MigrationManager',
    'is_compatible',
    'get_ba_version',
    'check_minimum_version',
]
