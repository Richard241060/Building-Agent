"""Base Service Implementation - Phase 2.1

Provides reusable base classes for BA services with common
functionality like lifecycle management, health checks, and metrics.
"""

import time
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from ba_components.interfaces.service import (
    IService,
    IServiceWithMetrics,
    ServiceContext,
    ServiceResult,
    ServiceHealth,
    ServiceStatus,
    ServiceError
)


logger = logging.getLogger(__name__)


class BaseService(IService):
    """Base service implementation with common functionality.
    
    Provides:
    - Lifecycle state tracking
    - Basic health checking
    - Initialization/shutdown boilerplate
    - Error handling patterns
    """
    
    def __init__(self, service_name: str):
        """Initialize base service.
        
        Args:
            service_name: Unique service identifier
        """
        self._service_name = service_name
        self._status = ServiceStatus.INITIALIZING
        self._initialized_at: Optional[datetime] = None
        self._last_error: Optional[str] = None
        self._dependency_checks: Dict[str, bool] = {}
        
        logger.info(f"[{self._service_name}] Service created")
    
    def get_service_name(self) -> str:
        """Get service name."""
        return self._service_name
    
    def initialize(self, context: ServiceContext) -> ServiceResult[None]:
        """Initialize service.
        
        Template method pattern - subclasses override _do_initialize().
        """
        try:
            logger.info(f"[{self._service_name}] Initializing...")
            
            # Call subclass initialization
            self._do_initialize(context)
            
            # Mark as ready
            self._status = ServiceStatus.READY
            self._initialized_at = datetime.now()
            
            logger.info(f"[{self._service_name}] ✓ Initialized successfully")
            return ServiceResult.ok(None)
            
        except Exception as e:
            self._status = ServiceStatus.UNHEALTHY
            self._last_error = str(e)
            logger.error(f"[{self._service_name}] ✗ Initialization failed: {e}")
            return ServiceResult.fail(str(e), error_code="INIT_FAILED")
    
    def shutdown(self) -> ServiceResult[None]:
        """Shutdown service.
        
        Template method pattern - subclasses override _do_shutdown().
        """
        try:
            logger.info(f"[{self._service_name}] Shutting down...")
            
            # Call subclass shutdown
            self._do_shutdown()
            
            # Mark as shutdown
            self._status = ServiceStatus.SHUTDOWN
            
            logger.info(f"[{self._service_name}] ✓ Shutdown complete")
            return ServiceResult.ok(None)
            
        except Exception as e:
            logger.error(f"[{self._service_name}] ✗ Shutdown failed: {e}")
            return ServiceResult.fail(str(e), error_code="SHUTDOWN_FAILED")
    
    def health_check(self) -> ServiceHealth:
        """Check service health."""
        # Calculate uptime
        uptime = None
        if self._initialized_at:
            uptime = (datetime.now() - self._initialized_at).total_seconds()
        
        # Perform checks
        checks = self._perform_health_checks()
        
        # Determine status
        if self._status == ServiceStatus.SHUTDOWN:
            status = ServiceStatus.SHUTDOWN
            message = "Service is shutdown"
        elif not all(checks.values()):
            status = ServiceStatus.DEGRADED
            failed = [k for k, v in checks.items() if not v]
            message = f"Health checks failing: {', '.join(failed)}"
        elif self._status == ServiceStatus.READY:
            status = ServiceStatus.READY
            message = "Service is healthy"
        else:
            status = self._status
            message = f"Service status: {self._status.value}"
        
        return ServiceHealth(
            status=status,
            message=message,
            checks=checks,
            last_check=datetime.now(),
            uptime_seconds=uptime
        )
    
    # Template methods for subclasses
    
    def _do_initialize(self, context: ServiceContext) -> None:
        """Subclass-specific initialization.
        
        Override this to implement custom initialization logic.
        
        Args:
            context: Initialization context
        
        Raises:
            Exception: If initialization fails
        """
        pass
    
    def _do_shutdown(self) -> None:
        """Subclass-specific shutdown.
        
        Override this to implement custom shutdown logic.
        
        Raises:
            Exception: If shutdown fails
        """
        pass
    
    def _perform_health_checks(self) -> Dict[str, bool]:
        """Perform health checks.
        
        Override this to implement custom health checks.
        
        Returns:
            Dict mapping check name to success boolean
        """
        return {
            "initialized": self._status != ServiceStatus.INITIALIZING,
            "not_shutdown": self._status != ServiceStatus.SHUTDOWN,
            "no_errors": self._last_error is None
        }
    
    # Helper methods
    
    def _set_degraded(self, reason: str):
        """Mark service as degraded."""
        self._status = ServiceStatus.DEGRADED
        self._last_error = reason
        logger.warning(f"[{self._service_name}] Service degraded: {reason}")
    
    def _set_unhealthy(self, reason: str):
        """Mark service as unhealthy."""
        self._status = ServiceStatus.UNHEALTHY
        self._last_error = reason
        logger.error(f"[{self._service_name}] Service unhealthy: {reason}")
    
    def _add_dependency_check(self, name: str, is_available: bool):
        """Add dependency check result."""
        self._dependency_checks[name] = is_available


class MetricsTrackingService(BaseService, IServiceWithMetrics):
    """Base service with metrics tracking.
    
    Automatically tracks:
    - Request count
    - Success/failure rates
    - Average latency
    - Error counts by type
    """
    
    def __init__(self, service_name: str):
        super().__init__(service_name)
        self._metrics = {
            'request_count': 0,
            'success_count': 0,
            'error_count': 0,
            'total_latency_ms': 0.0,
            'error_types': {}
        }
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get service metrics."""
        avg_latency = 0.0
        if self._metrics['request_count'] > 0:
            avg_latency = self._metrics['total_latency_ms'] / self._metrics['request_count']
        
        success_rate = 0.0
        if self._metrics['request_count'] > 0:
            success_rate = self._metrics['success_count'] / self._metrics['request_count']
        
        return {
            'request_count': self._metrics['request_count'],
            'success_count': self._metrics['success_count'],
            'error_count': self._metrics['error_count'],
            'success_rate': round(success_rate, 3),
            'average_latency_ms': round(avg_latency, 2),
            'error_types': dict(self._metrics['error_types'])
        }
    
    def reset_metrics(self) -> None:
        """Reset metrics counters."""
        self._metrics = {
            'request_count': 0,
            'success_count': 0,
            'error_count': 0,
            'total_latency_ms': 0.0,
            'error_types': {}
        }
        logger.info(f"[{self._service_name}] Metrics reset")
    
    def _track_request_start(self) -> float:
        """Track request start. Returns start time."""
        self._metrics['request_count'] += 1
        return time.time()
    
    def _track_request_end(self, start_time: float, success: bool, error_type: Optional[str] = None):
        """Track request end.
        
        Args:
            start_time: Start time from _track_request_start()
            success: Whether request succeeded
            error_type: Optional error type if failed
        """
        # Calculate latency
        latency_ms = (time.time() - start_time) * 1000
        self._metrics['total_latency_ms'] += latency_ms
        
        # Track success/failure
        if success:
            self._metrics['success_count'] += 1
        else:
            self._metrics['error_count'] += 1
            
            # Track error type
            if error_type:
                if error_type not in self._metrics['error_types']:
                    self._metrics['error_types'][error_type] = 0
                self._metrics['error_types'][error_type] += 1


# Decorator for automatic metrics tracking
def track_metrics(method):
    """Decorator to automatically track metrics for service methods.
    
    Usage:
        @track_metrics
        def my_service_method(self, ...):
            ...
    """
    def wrapper(self, *args, **kwargs):
        if not isinstance(self, MetricsTrackingService):
            # No metrics tracking, just call method
            return method(self, *args, **kwargs)
        
        start = self._track_request_start()
        
        try:
            result = method(self, *args, **kwargs)
            
            # Check if ServiceResult
            if isinstance(result, ServiceResult):
                success = result.success
                error_type = result.error_code if not success else None
            else:
                success = True
                error_type = None
            
            self._track_request_end(start, success, error_type)
            return result
            
        except Exception as e:
            self._track_request_end(start, False, type(e).__name__)
            raise
    
    return wrapper
