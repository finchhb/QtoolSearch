"""
src/cache.py - Request-level caching utilities.

Provides simple LRU cache for search queries and other expensive operations.
Thread-safe implementation using threading.Lock.
"""
import threading
import time
from collections import OrderedDict
from typing import Any, Dict, Optional, Callable, TypeVar, Generic
from functools import wraps

T = TypeVar('T')


class LRUCache(Generic[T]):
    """Thread-safe LRU cache with TTL support."""
    
    def __init__(self, max_size: int = 1000, ttl: float = 300.0):
        self.max_size = max_size
        self.ttl = ttl
        self._cache: OrderedDict[str, tuple[T, float]] = OrderedDict()
        self._lock = threading.Lock()
        self._hits = 0
        self._misses = 0
    
    def get(self, key: str) -> Optional[T]:
        with self._lock:
            if key not in self._cache:
                self._misses += 1
                return None
            value, timestamp = self._cache[key]
            if time.time() - timestamp > self.ttl:
                del self._cache[key]
                self._misses += 1
                return None
            # Move to end (most recently used)
            self._cache.move_to_end(key)
            self._hits += 1
            return value
    
    def set(self, key: str, value: T) -> None:
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
            self._cache[key] = (value, time.time())
            if len(self._cache) > self.max_size:
                self._cache.popitem(last=False)  # Remove least recently used
    
    def invalidate(self, key: str) -> bool:
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    def clear(self) -> None:
        with self._lock:
            self._cache.clear()
            self._hits = 0
            self._misses = 0
    
    def stats(self) -> Dict[str, Any]:
        with self._lock:
            total = self._hits + self._misses
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": self._hits / total if total > 0 else 0.0,
            }


# Global search cache instance
_search_cache: Optional[LRUCache[Dict[str, Any]]] = None
_search_cache_lock = threading.Lock()


def get_search_cache() -> LRUCache[Dict[str, Any]]:
    """Get or create the global search cache."""
    global _search_cache
    with _search_cache_lock:
        if _search_cache is None:
            _search_cache = LRUCache[Dict[str, Any]](max_size=5000, ttl=300.0)  # 5 min TTL
        return _search_cache


def cached_search(cache_key: Optional[str] = None, ttl: Optional[float] = None):
    """Decorator to cache search function results.
    
    Args:
        cache_key: Optional custom cache key function. If None, uses function args.
        ttl: Optional TTL override in seconds.
    """
    def decorator(func: Callable[..., Dict[str, Any]]) -> Callable[..., Dict[str, Any]]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Dict[str, Any]:
            cache = get_search_cache()
            # Generate cache key
            if cache_key:
                key = cache_key(*args, **kwargs)
            else:
                key = f"{func.__name__}:{args}:{sorted(kwargs.items())}"
            
            # Try to get from cache
            cached = cache.get(key)
            if cached is not None:
                return cached
            
            # Call function and cache result
            result = func(*args, **kwargs)
            cache.set(key, result)
            return result
        return wrapper
    return decorator


class RequestCache:
    """Per-request cache that lives for the duration of a single request.
    
    Usage:
        request_cache = RequestCache()
        # In request handler:
        result = request_cache.get_or_compute("key", lambda: expensive_operation())
    """
    
    def __init__(self):
        self._cache: Dict[str, Any] = {}
        self._lock = threading.Lock()
    
    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            return self._cache.get(key)
    
    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._cache[key] = value
    
    def get_or_compute(self, key: str, compute_fn: Callable[[], Any]) -> Any:
        with self._lock:
            if key in self._cache:
                return self._cache[key]
            value = compute_fn()
            self._cache[key] = value
            return value
    
    def invalidate(self, key: str) -> bool:
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    def clear(self) -> None:
        with self._lock:
            self._cache.clear()


# Thread-local request cache
_request_cache_local = threading.local()


def get_request_cache() -> RequestCache:
    """Get the request cache for the current thread."""
    if not hasattr(_request_cache_local, 'cache'):
        _request_cache_local.cache = RequestCache()
    return _request_cache_local.cache


def clear_request_cache() -> None:
    """Clear the request cache for the current thread."""
    if hasattr(_request_cache_local, 'cache'):
        _request_cache_local.cache.clear()
