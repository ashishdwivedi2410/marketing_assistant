"""Hands work to the background.

QUEUE_ENABLED=true  -> jobs go to Redis and run in the worker process (production).
QUEUE_ENABLED=false -> jobs run as background tasks inside the API process
                       (development: no Redis needed, works with the in-memory store).
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import Any

from app.core.logging import get_logger

log = get_logger(__name__)

_background: set[asyncio.Task] = set()
_pool: Any = None


async def enqueue(services: Any, job_name: str, *, at: float | None = None, **kwargs: Any) -> None:
    """Run a job now, or at a unix time `at` (scheduled posts, metric pulls)."""
    if services.settings.queue_enabled:
        pool = await _get_pool(services.settings.redis_url)
        options: dict[str, Any] = {}
        if at and at > time.time():
            options["_defer_until"] = datetime.fromtimestamp(at, tz=timezone.utc)
        await pool.enqueue_job(job_name, **options, **kwargs)
        return
    task = asyncio.create_task(_run_inline(services, job_name, kwargs, at))
    _background.add(task)
    task.add_done_callback(_background.discard)


async def _run_inline(services: Any, job_name: str, kwargs: dict[str, Any], at: float | None = None) -> None:
    from app.workers.jobs import JOBS  # imported here to avoid a circular import

    if at and at > time.time():
        await asyncio.sleep(at - time.time())
    try:
        await JOBS[job_name]({"services": services}, **kwargs)
    except Exception:
        log.exception("background job %s failed", job_name)


async def _get_pool(redis_url: str) -> Any:
    global _pool
    if _pool is None:
        from arq import create_pool
        from arq.connections import RedisSettings

        _pool = await create_pool(RedisSettings.from_dsn(redis_url))
    return _pool
