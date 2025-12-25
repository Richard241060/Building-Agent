"""
BA Core - Thread-Safe Patterns

Provides thread-safe patterns for the Building Agent:
- ThreadSafeSingleton: Lazy singleton with double-checked locking
- ThreadSafeRegistry: Thread-safe component registry

Usage:
    from ba_components.core.threading import ThreadSafeSingleton
    
    _tool_loader = ThreadSafeSingleton(lambda: FeatureToolLoader())
    loader = _tool_loader.get()  # Thread-safe access
"""

import threading
from typing import TypeVar, Generic, Callable, Optional, Dict

T = TypeVar('T')


class ThreadSafeSingleton(Generic[T]):
    """
    Thread-safe lazy singleton pattern using double-checked locking.
    
    This pattern ensures:
    - Only one instance is created
    - Thread-safe initialization
    - Lazy loading (created on first access)
    
    Example:
        >>> def create_loader():
        ...     return FeatureToolLoader(features_path='...')
        >>> 
        >>> _loader = ThreadSafeSingleton(create_loader)
        >>> loader = _loader.get()  # Creates instance on first call
        >>> loader2 = _loader.get()  # Returns same instance
        >>> assert loader is loader2
    """
    
    def __init__(self, factory: Callable[[], T]):
        """
        Initialize singleton with factory function.
        
        Args:
            factory: Callable that creates the instance
        """
        self._instance: Optional[T] = None
        self._lock = threading.Lock()
        self._factory = factory
    
    def get(self) -> T:
        """
        Get singleton instance (thread-safe).
        
        Uses double-checked locking pattern:
        1. First check without lock (fast path)
        2. Acquire lock only if instance is None
        3. Second check inside lock (ensures single creation)
        
        Returns:
            The singleton instance
        """
        # First check (without lock) - fast path for already initialized
        if self._instance is None:
            with self._lock:
                # Second check (with lock) - ensures single creation
                if self._instance is None:
                    self._instance = self._factory()
        return self._instance
    
    def reset(self):
        """
        Reset singleton (primarily for testing).
        
        Warning: Not safe to call while other threads are using the instance!
        """
        with self._lock:
            self._instance = None
    
    def is_initialized(self) -> bool:
        """Check if singleton has been initialized."""
        return self._instance is not None


class ThreadSafeRegistry(Generic[T]):
    """
    Thread-safe registry for named components.
    
    Allows registering and retrieving components by name
    in a thread-safe manner using a reentrant lock.
    
    Example:
        >>> registry = ThreadSafeRegistry[Tool]()
        >>> registry.register('search', SearchTool())
        >>> tool = registry.get('search')
    """
    
    def __init__(self):
        """Initialize empty registry."""
        self._items: Dict[str, T] = {}
        self._lock = threading.RLock()  # Reentrant for nested access
    
    def register(self, name: str, item: T) -> None:
        """
        Register item with name.
        
        Args:
            name: Unique name for the item
            item: Item to register
        """
        with self._lock:
            self._items[name] = item
    
    def unregister(self, name: str) -> Optional[T]:
        """
        Unregister and return item.
        
        Args:
            name: Name of item to remove
            
        Returns:
            The removed item, or None if not found
        """
        with self._lock:
            return self._items.pop(name, None)
    
    def get(self, name: str) -> Optional[T]:
        """
        Get item by name.
        
        Args:
            name: Name of item to retrieve
            
        Returns:
            The item, or None if not found
        """
        with self._lock:
            return self._items.get(name)
    
    def get_all(self) -> Dict[str, T]:
        """
        Get all items (returns a copy).
        
        Returns:
            Copy of all registered items
        """
        with self._lock:
            return dict(self._items)
    
    def contains(self, name: str) -> bool:
        """Check if name is registered."""
        with self._lock:
            return name in self._items
    
    def names(self) -> list:
        """Get list of all registered names."""
        with self._lock:
            return list(self._items.keys())
    
    def clear(self) -> None:
        """Clear all registered items."""
        with self._lock:
            self._items.clear()
    
    def __len__(self) -> int:
        """Get number of registered items."""
        with self._lock:
            return len(self._items)


class ThreadSafeCounter:
    """
    Thread-safe counter for statistics and metrics.
    
    Example:
        >>> counter = ThreadSafeCounter()
        >>> counter.increment('requests')
        >>> counter.increment('requests')
        >>> print(counter.get('requests'))  # 2
    """
    
    def __init__(self):
        """Initialize counter."""
        self._counts: Dict[str, int] = {}
        self._lock = threading.Lock()
    
    def increment(self, name: str, amount: int = 1) -> int:
        """
        Increment counter and return new value.
        
        Args:
            name: Counter name
            amount: Amount to increment (default: 1)
            
        Returns:
            New counter value
        """
        with self._lock:
            self._counts[name] = self._counts.get(name, 0) + amount
            return self._counts[name]
    
    def decrement(self, name: str, amount: int = 1) -> int:
        """
        Decrement counter and return new value.
        
        Args:
            name: Counter name
            amount: Amount to decrement (default: 1)
            
        Returns:
            New counter value
        """
        with self._lock:
            self._counts[name] = self._counts.get(name, 0) - amount
            return self._counts[name]
    
    def get(self, name: str) -> int:
        """Get current counter value."""
        with self._lock:
            return self._counts.get(name, 0)
    
    def get_all(self) -> Dict[str, int]:
        """Get all counter values."""
        with self._lock:
            return dict(self._counts)
    
    def reset(self, name: Optional[str] = None) -> None:
        """Reset counter(s) to zero."""
        with self._lock:
            if name:
                self._counts[name] = 0
            else:
                self._counts.clear()


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    'ThreadSafeSingleton',
    'ThreadSafeRegistry',
    'ThreadSafeCounter',
]
