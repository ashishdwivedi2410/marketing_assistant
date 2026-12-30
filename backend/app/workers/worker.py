"""The background worker process (used when QUEUE_ENABLED=true).

Run it next to the API:   arq app.workers.worker.WorkerSettings
Needs Redis (REDIS_URL) and the Postgres store, because the in-memory store
can't be shared between processes.
"""

from __future__ import annotations

from typing import Any

from arq.connections import RedisSettings

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.services.container import build_services
from app.workers.jobs import JOBS


async def startup(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    setup_logging(settings.log_level)
    ctx["services"] = build_services(settings)


async def shutdown(ctx: dict[str, Any]) -> None:
    services = ctx.get("services")
    if services is not None:
        await services.store.close()
        await services.cache.close()


class WorkerSettings:
    functions = list(JOBS.values())
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    max_jobs = 10
    job_timeout = 60 * 45  # video jobs can take a while
