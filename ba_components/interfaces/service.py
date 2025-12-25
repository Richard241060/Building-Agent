"""Generic Service Layer Interfaces - Phase 2.1

Provides base abstractions for all BA services following
the Service Layer Pattern for clean separation of concerns.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Generic, TypeVar
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class ServiceStatus(Enum):
    """Service lifecycle status."""
    INITIALIZING = "initializing"
    READY = "ready"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    SHUTDOWN = "shutdown"


@dataclass
class ServiceContext:
    """Standard context passed to service operations.
    
    Provides common metadata and configuration for service calls.
    """
    request_id: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def with_metadata(self, **kwargs) -> 'ServiceContext':
        """Create new context with additional metadata."""
        new_metadata = {**self.metadata, **kwargs}
        return ServiceContext(
            request_id=self.request_id,
            user_id=self.user_id,
            session_id=self.session_id,
            timestamp=self.timestamp,
            metadata=new_metadata
        )


T = TypeVar('T')


@dataclass
class ServiceResult(Generic[T]):
    """Standard result wrapper for service operations.
    
    Provides consistent return format across all services with
    success/failure indication, data payload, and error details.
    """
    success: bool
    data: Optional[T] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def ok(cls, data: T, **metadata) -> 'ServiceResult[T]':
        """Create successful result."""
        return cls(success=True, data=data, metadata=metadata)
    
    @classmethod
    def fail(cls, error: str, error_code: Optional[str] = None, **metadata) -> 'ServiceResult[T]':
        """Create failed result."""
        return cls(
            success=False,
            error=error,
            error_code=error_code,
            metadata=metadata
        )
    
    def unwrap(self) -> T:
        """Get data or raise exception if failed."""
        if not self.success:
            raise ServiceError(self.error or "Operation failed", self.error_code)
        return self.data
    
    def unwrap_or(self, default: T) -> T:
        """Get data or return default if failed."""
        return self.data if self.success else default


class ServiceError(Exception):
    """Base exception for service layer errors."""
    
    def __init__(self, message: str, code: Optional[str] = None):
        super().__init__(message)
        self.code = code
        self.message = message


class ServiceConfigurationError(ServiceError):
    """Service configuration error."""
    pass


class ServiceDependencyError(ServiceError):
    """Service dependency not available."""
    pass


@dataclass
class ServiceHealth:
    """Service health information."""
    status: ServiceStatus
    message: str
    checks: Dict[str, bool] = field(default_factory=dict)
    last_check: datetime = field(default_factory=datetime.now)
    uptime_seconds: Optional[float] = None
    
    @property
    def is_healthy(self) -> bool:
        """Check if service is healthy."""
        return self.status in [ServiceStatus.READY, ServiceStatus.DEGRADED]


class IService(ABC):
    """Base service interface.
    
    All BA services should implement this interface to provide
    standard lifecycle management and health monitoring.
    """
    
    @abstractmethod
    def initialize(self, context: ServiceContext) -> ServiceResult[None]:
        """Initialize service with context.
        
        Called once during service startup. Should setup resources,
        validate configuration, and verify dependencies.
        
        Args:
            context: Initialization context
            
        Returns:
            ServiceResult indicating initialization success/failure
        """
        pass
    
    @abstractmethod
    def shutdown(self) -> ServiceResult[None]:
        """Gracefully shutdown service.
        
        Called during application shutdown. Should cleanup resources,
        close connections, and save state if needed.
        
        Returns:
            ServiceResult indicating shutdown success/failure
        """
        pass
    
    @abstractmethod
    def health_check(self) -> ServiceHealth:
        """Check service health status.
        
        Should verify:
        - Service is initialized and ready
        - Dependencies are available
        - Resources are accessible
        - No critical errors
        
        Returns:
            ServiceHealth with current status
        """
        pass
    
    @abstractmethod
    def get_service_name(self) -> str:
        """Get service identifier name.
        
        Returns:
            Service name (e.g., 'tool_service', 'memory_service')
        """
        pass


class IServiceWithCache(IService):
    """Service interface with caching capability."""
    
    @abstractmethod
    def clear_cache(self) -> ServiceResult[None]:
        """Clear service cache."""
        pass
    
    @abstractmethod
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        pass


class IServiceWithMetrics(IService):
    """Service interface with metrics tracking."""
    
    @abstractmethod
    def get_metrics(self) -> Dict[str, Any]:
        """Get service metrics.
        
        Returns:
            Dict with metrics like:
            - request_count
            - error_count
            - average_latency_ms
            - success_rate
        """
        pass
    
    @abstractmethod
    def reset_metrics(self) -> None:
        """Reset metrics counters."""
        pass


# Type aliases for common patterns
ServiceFactory = callable  # Callable[..., IService]
ServiceProvider = callable  # Callable[[str], Optional[IService]]
