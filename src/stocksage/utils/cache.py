"""Disk cache wrapper with TTL support."""

from __future__ import annotations

import asyncio
import functools
import hashlib
import json
from typing import Any

from diskcache import Cache

from stocksage.config.settings import get_cache_path

TTL_MARKET = 7200  # 2 hours
TTL_FILINGS = 86400  # 24 hours
TTL_MACRO = 43200  # 12 hours

_cache: Cache | None = None


def get_cache() -> Cache:
    global _cache
    if _cache is None:
        _cache = Cache(str(get_cache_path()))
    return _cache


def _make_key(func_name: str, args: tuple, kwargs: dict) -> str:
    raw = json.dumps({"f": func_name, "a": str(args), "k": str(sorted(kwargs.items()))})
    return hashlib.sha256(raw.encode()).hexdigest()


def cached(ttl: int = TTL_FILINGS):
    """Decorator that caches async function results to disk."""

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            cache = get_cache()
            key = _make_key(func.__qualname__, args, kwargs)
            result = cache.get(key)
            if result is not None:
                return result
            result = await func(*args, **kwargs)
            cache.set(key, result, expire=ttl)
            return result

        return wrapper

    return decorator


def clear_cache() -> None:
    cache = get_cache()
    cache.clear()


async def clear_cache_async() -> None:
    await asyncio.to_thread(clear_cache)
