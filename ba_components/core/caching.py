"""BA Core - Caching"""
from typing import Any, Optional, Callable, Dict, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import OrderedDict
import threading
import hashlib
from functools import wraps

@dataclass
class CacheEntry:
    key: str
    value: Any
    created_at: datetime = field(default_factory=datetime.now)
    ttl: Optional[int] = None
    hits: int = 0
    
    def is_expired(self) -> bool:
        if self.ttl is None:
            return False
        age = (datetime.now() - self.created_at).total_seconds()
        return age > self.ttl
    
    def get_age(self) -> float:
        return (datetime.now() - self.created_at).total_seconds()

class MemoryCache:
    def __init__(self, max_size: int = 1000, default_ttl: Optional[int] = None):
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._cache: OrderedDict = OrderedDict()
        self._lock = threading.RLock()
        self._hits = 0
        self._misses = 0
        self._evictions = 0
    
    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            if key not in self._cache:
                self._misses += 1
                return default
            entry = self._cache[key]
            if entry.is_expired():
                del self._cache[key]
                self._misses += 1
                return default
            self._cache.move_to_end(key)
            entry.hits += 1
            self._hits += 1
            return entry.value
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        with self._lock:
            if ttl is None:
                ttl = self._default_ttl
            entry = CacheEntry(key=key, value=value, ttl=ttl)
            if key in self._cache:
                del self._cache[key]
            self._cache[key] = entry
            while len(self._cache) > self._max_size:
                self._cache.popitem(last=False)
                self._evictions += 1
    
    def delete(self, key: str) -> bool:
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    def has(self, key: str) -> bool:
        with self._lock:
            if key not in self._cache:
                return False
            entry = self._cache[key]
            if entry.is_expired():
                del self._cache[key]
                return False
            return True
    
    def clear(self):
        with self._lock:
            self._cache.clear()
    
    def cleanup_expired(self) -> int:
        with self._lock:
            expired_keys = [key for key, entry in self._cache.items() if entry.is_expired()]
            for key in expired_keys:
                del self._cache[key]
            return len(expired_keys)
    
    def size(self) -> int:
        with self._lock:
            return len(self._cache)
    
    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            total_requests = self._hits + self._misses
            hit_rate = self._hits / total_requests if total_requests > 0 else 0
            return {
                'size': len(self._cache),
                'max_size': self._max_size,
                'hits': self._hits,
                'misses': self._misses,
                'hit_rate': round(hit_rate, 3),
                'evictions': self._evictions,
            }
    
    def reset_stats(self):
        with self._lock:
            self._hits = 0
            self._misses = 0
            self._evictions = 0

def _make_key(func: Callable, args: Tuple, kwargs: Dict) -> str:
    key_parts = [func.__module__, func.__name__]
    if args:
        args_str = ','.join(str(arg) for arg in args)
        key_parts.append(args_str)
    if kwargs:
        kwargs_str = ','.join(f"{k}={v}" for k, v in sorted(kwargs.items()))
        key_parts.append(kwargs_str)
    key_string = '|'.join(key_parts)
    key_hash = hashlib.md5(key_string.encode()).hexdigest()
    return f"{func.__name__}:{key_hash}"

_global_cache = MemoryCache(max_size=1000, default_ttl=3600)

def cached(ttl: Optional[int] = None, cache_instance: Optional[MemoryCache] = None,
           key_func: Optional[Callable] = None):
    cache = cache_instance or _global_cache
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            key = key_func(args, kwargs) if key_func else _make_key(func, args, kwargs)
            result = cache.get(key)
            if result is not None:
                return result
            result = func(*args, **kwargs)
            cache.set(key, result, ttl=ttl)
            return result
        wrapper.cache_clear = lambda: cache.clear()
        wrapper.cache_stats = lambda: cache.get_stats()
        return wrapper
    return decorator

def get_global_cache() -> MemoryCache:
    return _global_cache

class CacheManager:
    def __init__(self):
        self._caches: Dict[str, MemoryCache] = {}
        self._lock = threading.RLock()
    
    def create(self, name: str, max_size: int = 1000, default_ttl: Optional[int] = None) -> MemoryCache:
        with self._lock:
            cache = MemoryCache(max_size=max_size, default_ttl=default_ttl)
            self._caches[name] = cache
            return cache
    
    def get(self, name: str) -> Optional[MemoryCache]:
        with self._lock:
            return self._caches.get(name)
    
    def delete(self, name: str) -> bool:
        with self._lock:
            if name in self._caches:
                del self._caches[name]
                return True
            return False
    
    def clear_all(self):
        with self._lock:
            for cache in self._caches.values():
                cache.clear()
    
    def get_all_stats(self) -> Dict[str, Dict]:
        with self._lock:
            return {name: cache.get_stats() for name, cache in self._caches.items()}

__all__ = ['CacheEntry', 'MemoryCache', 'CacheManager', 'cached', 'get_global_cache']
