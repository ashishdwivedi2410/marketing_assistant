"""A small cache for repeated lookups, so the same search isn't paid for twice.

Where it lives:
  CACHE_URL set   Redis (production uses its own Redis container, separate from the
                  job queue's Redis, so it can drop old entries when full without
                  touching queued jobs)
  CACHE_URL empty in memory, per process (fine for local runs)
  CACHE_TTL_HOURS=0 turns caching off

What's cached:
  - YouTube search (CACHE_TTL_HOURS) and channel videos (1 hour, because 24h Watch
    measures how fast views grow), Reddit posts and search (CACHE_TTL_HOURS),
    Pexels footage search (24 hours)
  - the research agents' answers (Trends, Reddit, YouTube, Keywords) for the same
    inputs, for the hours in each agent's connect.py ("cache_hours")
A cache problem never breaks a request: it's logged and the lookup runs normally.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from typing import Any

from app.core.logging import get_logger

log = get_logger(__name__)
PREFIX = "md:cache:"


def cache_key(namespace: str, parts: Any) -> str:
    """A stable key from any JSON-able parts (never put secrets in parts)."""
    digest = hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:32]
    return f"{PREFIX}{namespace}:{digest}"


class NullCache:
    kind = "off"

    async def get(self, key: str) -> Any | None:
        return None

    async def set(self, key: str, value: Any, ttl_seconds: float) -> None:
        return None

    async def clear(self) -> None:
        return None

    async def close(self) -> None:
        return None


class MemoryCache(NullCache):
    kind = "memory"

    def __init__(self, max_entries: int = 2000):
        self.max_entries = max_entries
        self._items: OrderedDict[str, tuple[float, str]] = OrderedDict()

    async def get(self, key: str) -> Any | None:
        item = self._items.get(key)
        if item is None:
            return None
        expires_at, raw = item
        if time.monotonic() > expires_at:
            self._items.pop(key, None)
            return None
        return json.loads(raw)

    async def set(self, key: str, value: Any, ttl_seconds: float) -> None:
        self._items[key] = (time.monotonic() + ttl_seconds, json.dumps(value, default=str))
        self._items.move_to_end(key)
        while len(self._items) > self.max_entries:
            self._items.popitem(last=False)

    async def clear(self) -> None:
        self._items.clear()


class RedisCache(NullCache):
    kind = "redis"

    def __init__(self, url: str, client: Any = None):
        if client is None:
            from redis import asyncio as aioredis

            client = aioredis.from_url(url, decode_responses=True, socket_timeout=2, socket_connect_timeout=2)
        self.client = client

    async def get(self, key: str) -> Any | None:
        try:
            raw = await self.client.get(key)
        except Exception as exc:  # noqa: BLE001 - the cache is optional
            log.warning("cache read failed: %s", exc)
            return None
        return json.loads(raw) if raw else None

    async def set(self, key: str, value: Any, ttl_seconds: float) -> None:
        try:
            await self.client.set(key, json.dumps(value, default=str), ex=max(1, int(ttl_seconds)))
        except Exception as exc:  # noqa: BLE001 - the cache is optional
            log.warning("cache write failed: %s", exc)

    async def clear(self) -> None:
        async for key in self.client.scan_iter(match=f"{PREFIX}*"):
            await self.client.delete(key)

    async def close(self) -> None:
        try:
            await self.client.aclose()
        except Exception as exc:  # noqa: BLE001 - closing at shutdown; nothing else to do
            log.debug("cache close failed: %s", exc)


def create_cache(settings: Any) -> NullCache:
    if settings.cache_ttl_hours <= 0:
        return NullCache()
    if settings.cache_url:
        return RedisCache(settings.cache_url)
    return MemoryCache()


async def cached(cache: NullCache | None, namespace: str, parts: Any, ttl_seconds: float,
                 factory: Callable[[], Awaitable[Any]]) -> Any:
    """Returns the cached value for these parts, or runs factory() and caches its result."""
    if cache is None or ttl_seconds <= 0:
        return await factory()
    key = cache_key(namespace, parts)
    hit = await cache.get(key)
    if hit is not None:
        return hit
    value = await factory()
    if value is not None:
        await cache.set(key, value, ttl_seconds)
    return value
