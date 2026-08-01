"""
In-memory cache replacement for Redis.
All external API responses are cached here with configurable TTL.
"""

import json
import hashlib
import time
from typing import Any, Dict, Tuple
import asyncio

from app.core.config import settings

# Global dictionary store: key -> (value, expiry_timestamp)
_cache_store: Dict[str, Tuple[Any, float]] = {}
_cache_lock = asyncio.Lock()


async def init_redis() -> None:
    """Initialize the cache (clear it). Kept for compatibility."""
    global _cache_store
    async with _cache_lock:
        _cache_store = {}


async def close_redis() -> None:
    """Close the cache (clear it). Kept for compatibility."""
    global _cache_store
    async with _cache_lock:
        _cache_store = {}


def make_cache_key(prefix: str, *parts: str) -> str:
    """
    Build a deterministic cache key from a prefix and variable parts.
    Hashes long keys to keep them under practical key-size limits.
    """
    raw = ":".join(str(p) for p in parts)
    if len(raw) > 200:
        raw = hashlib.sha256(raw.encode()).hexdigest()
    return f"tripcraft:{prefix}:{raw}"


async def cache_get(key: str) -> Any | None:
    """
    Retrieve a cached value. Returns None on miss or expiration.
    """
    async with _cache_lock:
        if key in _cache_store:
            value, expiry = _cache_store[key]
            if time.monotonic() <= expiry:
                return value
            else:
                del _cache_store[key]
        return None


async def cache_set(key: str, value: Any, ttl: int | None = None) -> None:
    """
    Store a value in cache with TTL (seconds).
    Defaults to the configured cache_ttl_seconds.
    """
    ttl = ttl or settings.cache_ttl_seconds
    expiry = time.monotonic() + ttl
    
    async with _cache_lock:
        _cache_store[key] = (value, expiry)


async def check_redis_health() -> bool:
    """Check cache health (always True for in-memory). Kept for compatibility."""
    return True
