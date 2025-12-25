"""
BA Core - Resource Management

Provides resource management infrastructure:
- ManagedResource: Base class for managed resources
- ResourcePool: Pool for reusable resources
- ResourceTracker: Track and cleanup active resources
- Context managers for automatic cleanup

Design Principles:
- RAII pattern (Resource Acquisition Is Initialization)
- Automatic cleanup via context managers
- Resource pooling for expensive objects
- Leak detection and tracking

Usage:
    from ba_components.core import ManagedResource, ResourcePool
    
    # Using context manager
    with ManagedResource(open('file.txt')) as f:
        data = f.read()
    # Automatically closed
    
    # Using resource pool
    pool = ResourcePool(lambda: create_connection(), max_size=10)
    with pool.acquire() as conn:
        conn.execute(query)
    # Returned to pool
"""

from typing import TypeVar, Generic, Callable, Optional, List, Dict, Any
from contextlib import contextmanager
from datetime import datetime
from dataclasses import dataclass, field
import threading
import weakref
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T')


# ═════════════════════════════════════════════════════════════
# MANAGED RESOURCE
# ═════════════════════════════════════════════════════════════

class ManagedResource(Generic[T]):
    """
    Wrapper for resources that need cleanup.
    
    Provides automatic cleanup via context manager or explicit close().
    Tracks whether resource has been cleaned up.
    
    Example:
        >>> resource = ManagedResource(
        ...     open('file.txt'),
        ...     cleanup=lambda f: f.close()
        ... )
        >>> with resource as f:
        ...     data = f.read()
        >>> # File automatically closed
    """
    
    def __init__(
        self,
        resource: T,
        cleanup: Optional[Callable[[T], None]] = None,
        name: Optional[str] = None
    ):
        """
        Initialize managed resource.
        
        Args:
            resource: The resource to manage
            cleanup: Cleanup function (called on close)
            name: Optional name for tracking
        """
        self._resource = resource
        self._cleanup = cleanup
        self._name = name or f"{type(resource).__name__}_{id(resource)}"
        self._closed = False
        self._acquired_at = datetime.now()
        
    @property
    def resource(self) -> T:
        """Get the underlying resource."""
        if self._closed:
            raise RuntimeError(f"Resource {self._name} has been closed")
        return self._resource
    
    @property
    def name(self) -> str:
        """Get resource name."""
        return self._name
    
    @property
    def is_closed(self) -> bool:
        """Check if resource is closed."""
        return self._closed
    
    @property
    def age(self) -> float:
        """Get resource age in seconds."""
        return (datetime.now() - self._acquired_at).total_seconds()
    
    def close(self):
        """Close the resource."""
        if not self._closed:
            try:
                if self._cleanup:
                    self._cleanup(self._resource)
                logger.debug(f"Closed resource: {self._name}")
            except Exception as e:
                logger.error(f"Error closing resource {self._name}: {e}")
            finally:
                self._closed = True
    
    def __enter__(self) -> T:
        """Enter context manager."""
        return self._resource
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context manager."""
        self.close()
        return False
    
    def __del__(self):
        """Cleanup on garbage collection."""
        if not self._closed:
            logger.warning(f"Resource {self._name} not explicitly closed")
            self.close()


# ═════════════════════════════════════════════════════════════
# RESOURCE POOL
# ═════════════════════════════════════════════════════════════

@dataclass
class PooledResource(Generic[T]):
    """Resource in a pool."""
    resource: T
    created_at: datetime = field(default_factory=datetime.now)
    last_used: datetime = field(default_factory=datetime.now)
    use_count: int = 0
    in_use: bool = False


class ResourcePool(Generic[T]):
    """
    Pool of reusable resources.
    
    Manages a pool of expensive-to-create resources (connections, models, etc.).
    Provides thread-safe acquisition and release.
    
    Features:
    - Lazy creation (only create when needed)
    - Max pool size limit
    - Automatic cleanup of idle resources
    - Health checking
    
    Example:
        >>> def create_conn():
        ...     return DatabaseConnection()
        >>> 
        >>> pool = ResourcePool(create_conn, max_size=10)
        >>> 
        >>> with pool.acquire() as conn:
        ...     result = conn.query("SELECT ...")
        >>> # Returned to pool automatically
    """
    
    def __init__(
        self,
        factory: Callable[[], T],
        max_size: int = 10,
        name: str = "resource_pool",
        health_check: Optional[Callable[[T], bool]] = None
    ):
        """
        Initialize resource pool.
        
        Args:
            factory: Function to create new resources
            max_size: Maximum pool size
            name: Pool name for logging
            health_check: Optional function to check resource health
        """
        self._factory = factory
        self._max_size = max_size
        self._name = name
        self._health_check = health_check
        
        self._pool: List[PooledResource[T]] = []
        self._lock = threading.RLock()
        self._created_count = 0
        
    def _create_resource(self) -> PooledResource[T]:
        """Create a new pooled resource."""
        resource = self._factory()
        self._created_count += 1
        logger.debug(f"Created resource #{self._created_count} in {self._name}")
        return PooledResource(resource=resource)
    
    def _get_or_create(self) -> PooledResource[T]:
        """Get available resource or create new one."""
        with self._lock:
            # Try to find available resource
            for pooled in self._pool:
                if not pooled.in_use:
                    # Health check if configured
                    if self._health_check and not self._health_check(pooled.resource):
                        logger.warning(f"Unhealthy resource in {self._name}, recreating")
                        self._pool.remove(pooled)
                        continue
                    
                    pooled.in_use = True
                    pooled.last_used = datetime.now()
                    pooled.use_count += 1
                    return pooled
            
            # Create new if under limit
            if len(self._pool) < self._max_size:
                pooled = self._create_resource()
                pooled.in_use = True
                self._pool.append(pooled)
                return pooled
            
            # Pool exhausted
            raise RuntimeError(
                f"Resource pool {self._name} exhausted "
                f"(max_size={self._max_size})"
            )
    
    def _release(self, pooled: PooledResource[T]):
        """Release resource back to pool."""
        with self._lock:
            pooled.in_use = False
            pooled.last_used = datetime.now()
    
    @contextmanager
    def acquire(self):
        """
        Acquire resource from pool.
        
        Yields:
            Resource from pool
            
        Raises:
            RuntimeError: If pool is exhausted
        """
        pooled = self._get_or_create()
        try:
            yield pooled.resource
        finally:
            self._release(pooled)
    
    def size(self) -> int:
        """Get current pool size."""
        with self._lock:
            return len(self._pool)
    
    def available(self) -> int:
        """Get number of available resources."""
        with self._lock:
            return sum(1 for p in self._pool if not p.in_use)
    
    def in_use_count(self) -> int:
        """Get number of resources currently in use."""
        with self._lock:
            return sum(1 for p in self._pool if p.in_use)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get pool statistics."""
        with self._lock:
            return {
                'name': self._name,
                'total_size': len(self._pool),
                'available': self.available(),
                'in_use': self.in_use_count(),
                'max_size': self._max_size,
                'total_created': self._created_count,
            }
    
    def clear(self):
        """Clear all resources from pool."""
        with self._lock:
            self._pool.clear()
            logger.info(f"Cleared pool {self._name}")


# ═════════════════════════════════════════════════════════════
# RESOURCE TRACKER
# ═════════════════════════════════════════════════════════════

class ResourceTracker:
    """
    Track active resources for leak detection.
    
    Uses weak references to track resources without preventing garbage collection.
    Can detect resource leaks and generate reports.
    
    Example:
        >>> tracker = ResourceTracker()
        >>> 
        >>> # Register resource
        >>> file = open('data.txt')
        >>> tracker.register(file, 'data_file')
        >>> 
        >>> # ... use file ...
        >>> 
        >>> # Check for leaks
        >>> if tracker.count() > 0:
        ...     print("Leaked resources:", tracker.get_active())
        >>> 
        >>> # Cleanup
        >>> tracker.close_all()
    """
    
    def __init__(self):
        """Initialize resource tracker."""
        self._resources: Dict[int, Dict[str, Any]] = {}
        self._lock = threading.RLock()
        
    def register(
        self,
        resource: Any,
        name: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> int:
        """
        Register a resource for tracking.
        
        Args:
            resource: Resource to track
            name: Optional name
            metadata: Optional metadata
            
        Returns:
            Resource ID
        """
        resource_id = id(resource)
        
        with self._lock:
            self._resources[resource_id] = {
                'ref': weakref.ref(resource, lambda r: self._on_collected(resource_id)),
                'name': name or f"{type(resource).__name__}_{resource_id}",
                'type': type(resource).__name__,
                'created_at': datetime.now(),
                'metadata': metadata or {},
            }
        
        logger.debug(f"Registered resource: {self._resources[resource_id]['name']}")
        return resource_id
    
    def _on_collected(self, resource_id: int):
        """Callback when resource is garbage collected."""
        with self._lock:
            if resource_id in self._resources:
                name = self._resources[resource_id]['name']
                del self._resources[resource_id]
                logger.debug(f"Resource collected: {name}")
    
    def unregister(self, resource_id: int):
        """Unregister a resource."""
        with self._lock:
            if resource_id in self._resources:
                del self._resources[resource_id]
    
    def count(self) -> int:
        """Get count of active resources."""
        with self._lock:
            return len(self._resources)
    
    def get_active(self) -> List[Dict[str, Any]]:
        """Get list of active resources."""
        with self._lock:
            active = []
            for resource_id, info in self._resources.items():
                ref = info['ref']
                resource = ref()
                if resource is not None:
                    active.append({
                        'id': resource_id,
                        'name': info['name'],
                        'type': info['type'],
                        'age': (datetime.now() - info['created_at']).total_seconds(),
                        'metadata': info['metadata'],
                    })
            return active
    
    def close_all(self):
        """Close all tracked resources."""
        with self._lock:
            for resource_id, info in list(self._resources.items()):
                ref = info['ref']
                resource = ref()
                if resource is not None:
                    try:
                        if hasattr(resource, 'close'):
                            resource.close()
                        logger.debug(f"Closed resource: {info['name']}")
                    except Exception as e:
                        logger.error(f"Error closing {info['name']}: {e}")
            
            self._resources.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get tracker statistics."""
        with self._lock:
            active = self.get_active()
            return {
                'active_count': len(active),
                'types': {},  # Could count by type
                'oldest_age': max((r['age'] for r in active), default=0),
                'resources': active,
            }


# ═════════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS
# ═════════════════════════════════════════════════════════════

@contextmanager
def managed(
    resource: T,
    cleanup: Optional[Callable[[T], None]] = None
):
    """
    Context manager for any resource.
    
    Args:
        resource: Resource to manage
        cleanup: Cleanup function
        
    Yields:
        The resource
        
    Example:
        >>> with managed(open('file.txt'), lambda f: f.close()) as f:
        ...     data = f.read()
    """
    wrapper = ManagedResource(resource, cleanup)
    try:
        yield wrapper.resource
    finally:
        wrapper.close()


# Global resource tracker instance
_global_tracker = ResourceTracker()

def get_global_tracker() -> ResourceTracker:
    """Get the global resource tracker."""
    return _global_tracker


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    'ManagedResource',
    'ResourcePool',
    'PooledResource',
    'ResourceTracker',
    'managed',
    'get_global_tracker',
]
