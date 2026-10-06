"""
High-Performance Caching Subsystem (Redis + In-Memory Fallback).

Sprint 8 Performance Optimization:
Provides multi-tier asynchronous caching for API endpoints and database queries:
- Primary backend: Redis (via redis.asyncio)
- Resilient fallback: Thread-safe in-memory LRU/TTL cache
- Declarative @cached decorator for async route handlers and service methods
- Pattern-based cache invalidation for write/update operations
- Observability and hit/miss performance metrics
"""

from __future__ import annotations

import asyncio
from collections import OrderedDict
from collections.abc import Callable
import functools
import json
import logging
import time
from typing import Any, Optional

from pydantic import BaseModel

from app.config import get_settings

logger = logging.getLogger("app.core.cache")


class MemoryCacheBackend:
    """
    Thread-safe, high-speed in-memory LRU cache with per-item TTL expiration.
    Guarantees seamless zero-configuration caching even when Redis is offline.
    """

    def __init__(self, max_size: int = 5000, default_ttl_sec: int = 300) -> None:
        self.max_size = max_size
        self.default_ttl = default_ttl_sec
        self._store: OrderedDict[str, tuple[Any, float]] = OrderedDict()
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            if key not in self._store:
                return None
            value, expires_at = self._store[key]
            if expires_at and time.time() > expires_at:
                del self._store[key]
                return None
            # Move to end for LRU ordering
            self._store.move_to_end(key)
            return value

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        async with self._lock:
            eff_ttl = ttl if ttl is not None else self.default_ttl
            expires_at = time.time() + eff_ttl if eff_ttl > 0 else 0
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = (value, expires_at)
            # Evict oldest if exceeding capacity
            if len(self._store) > self.max_size:
                self._store.popitem(last=False)

    async def delete(self, key: str) -> bool:
        async with self._lock:
            if key in self._store:
                del self._store[key]
                return True
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """Delete keys matching wildcard pattern (e.g. 'patients:*')."""
        import fnmatch

        async with self._lock:
            keys_to_del = [k for k in self._store if fnmatch.fnmatch(k, pattern)]
            for k in keys_to_del:
                del self._store[k]
            return len(keys_to_del)

    async def clear(self) -> None:
        async with self._lock:
            self._store.clear()

    async def count(self) -> int:
        async with self._lock:
            # Clean expired keys during count
            now = time.time()
            expired = [k for k, (_, exp) in self._store.items() if exp and now > exp]
            for k in expired:
                del self._store[k]
            return len(self._store)


class CacheService:
    """
    Unified Cache Service managing Redis and In-Memory fallback operations.
    """

    def __init__(self) -> None:
        self._redis_client: Any = None
        self._memory_cache = MemoryCacheBackend()
        self._is_redis_available = False
        self._hits = 0
        self._misses = 0
        self._initialized = False

    async def initialize(self) -> None:
        """Attempt Redis connection; fallback to in-memory gracefully."""
        if self._initialized:
            return

        settings = get_settings()
        try:
            import redis.asyncio as aioredis

            client = aioredis.from_url(
                settings.get_redis_url,
                socket_connect_timeout=1.0,
                socket_timeout=1.0,
                decode_responses=True,
            )
            # Verify connectivity
            await client.ping()
            self._redis_client = client
            self._is_redis_available = True
            logger.info("Connected to Redis cache backend at %s", settings.redis_host)
        except Exception as exc:
            self._is_redis_available = False
            self._redis_client = None
            logger.warning("Redis unavailable (%s); using in-memory LRU cache fallback.", exc)

        self._initialized = True

    async def close(self) -> None:
        """Close cache connections gracefully on application shutdown."""
        if self._redis_client:
            try:
                if hasattr(self._redis_client, "aclose"):
                    await self._redis_client.aclose()
                elif hasattr(self._redis_client, "close"):
                    await self._redis_client.close()
            except Exception as e:
                logger.debug("Error closing Redis client: %s", e)
        self._redis_client = None
        self._is_redis_available = False
        self._initialized = False

    def _serialize(self, value: Any) -> str:
        """Serialize payload to JSON string."""
        if isinstance(value, BaseModel):
            return value.model_dump_json()
        if isinstance(value, (dict, list, str, int, float, bool)) or value is None:
            return json.dumps(value, default=str)
        return json.dumps(value, default=str)

    def _deserialize(self, raw: str) -> Any:
        """Deserialize JSON string back to Python types."""
        try:
            return json.loads(raw)
        except Exception:
            return raw

    async def get(self, key: str) -> Optional[Any]:
        """Fetch item from cache. Checks Redis first, falls back to memory."""
        if not self._initialized:
            await self.initialize()

        if self._is_redis_available and self._redis_client:
            try:
                raw = await self._redis_client.get(key)
                if raw is not None:
                    self._hits += 1
                    return self._deserialize(raw)
                self._misses += 1
                return None
            except Exception as exc:
                logger.debug("Redis get error (%s); falling back to memory.", exc)

        val = await self._memory_cache.get(key)
        if val is not None:
            self._hits += 1
        else:
            self._misses += 1
        return val

    async def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        """Store item in cache with TTL."""
        if not self._initialized:
            await self.initialize()

        # Always update memory cache for fallback readiness
        await self._memory_cache.set(key, value, ttl=ttl_seconds)

        if self._is_redis_available and self._redis_client:
            try:
                serialized = self._serialize(value)
                await self._redis_client.set(key, serialized, ex=ttl_seconds)
            except Exception as exc:
                logger.debug("Redis set error: %s", exc)

    async def delete(self, key: str) -> bool:
        """Delete specific cache key."""
        if not self._initialized:
            await self.initialize()

        res_mem = await self._memory_cache.delete(key)
        res_redis = False

        if self._is_redis_available and self._redis_client:
            try:
                deleted = await self._redis_client.delete(key)
                res_redis = bool(deleted)
            except Exception as exc:
                logger.debug("Redis delete error: %s", exc)

        return res_mem or res_redis

    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate all keys matching pattern (e.g. 'patient:*', 'patients:list:*').
        """
        if not self._initialized:
            await self.initialize()

        count_mem = await self._memory_cache.delete_pattern(pattern)
        count_redis = 0

        if self._is_redis_available and self._redis_client:
            try:
                keys = []
                async for key in self._redis_client.scan_iter(match=pattern):
                    keys.append(key)
                if keys:
                    count_redis = await self._redis_client.delete(*keys)
            except Exception as exc:
                logger.debug("Redis scan/delete pattern error: %s", exc)

        return max(count_mem, count_redis)

    async def clear(self) -> None:
        """Flush cache."""
        await self._memory_cache.clear()
        if self._is_redis_available and self._redis_client:
            try:
                await self._redis_client.flushdb()
            except Exception as exc:
                logger.debug("Redis flush error: %s", exc)

    async def get_stats(self) -> dict[str, Any]:
        """Return cache health and performance statistics."""
        total = self._hits + self._misses
        ratio = round((self._hits / total * 100), 2) if total > 0 else 0.0
        keys_count = await self._memory_cache.count()
        return {
            "backend": "redis" if self._is_redis_available else "memory_lru",
            "redis_connected": self._is_redis_available,
            "hits": self._hits,
            "misses": self._misses,
            "hit_ratio_percent": ratio,
            "cached_keys_count": keys_count,
        }


# Global singleton instance
_cache_instance: Optional[CacheService] = None


def get_cache_service() -> CacheService:
    """Return application-wide CacheService instance."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = CacheService()
    return _cache_instance


def cached(
    prefix: str,
    ttl_seconds: int = 300,
    key_builder: Optional[Callable[..., str]] = None,
):
    """
    Decorator for caching asynchronous function / endpoint responses.

    Args:
        prefix: Namespace prefix for the key (e.g. 'patients')
        ttl_seconds: Time to live in seconds (default 300 = 5 min)
        key_builder: Optional custom key builder function
    """

    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            cache = get_cache_service()

            if key_builder:
                key = f"{prefix}:{key_builder(*args, **kwargs)}"
            else:
                # Build deterministic key from args and kwargs
                arg_strs = [str(a) for a in args if not hasattr(a, "execute")]  # Skip db sessions
                kwarg_strs = [f"{k}={v}" for k, v in sorted(kwargs.items()) if k not in ("db", "session")]
                key_parts = ":".join(arg_strs + kwarg_strs)
                key = f"{prefix}:{key_parts}" if key_parts else prefix

            cached_val = await cache.get(key)
            if cached_val is not None:
                return cached_val

            result = await func(*args, **kwargs)
            if result is not None:
                await cache.set(key, result, ttl_seconds=ttl_seconds)

            return result

        return wrapper

    return decorator
