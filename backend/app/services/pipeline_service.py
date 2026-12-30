"""Pipeline jobs: one job = one post moving through the 6 teams.

Statuses, in order:
  queued -> running -> awaiting_approval -> approved -> (scheduled) -> published
Side paths: waiting_for_agents (ai-agents not installed yet), changes_requested,
rejected, failed. `publishing` is used by the manual publish_post job.
"""

from __future__ import annotations

import time
from typing import Any

from app.services.container import Services
from app.services.store import new_id
from app.workers.queue import enqueue

STATUSES = (
    "queued", "running", "waiting_for_agents", "awaiting_approval", "changes_requested",
    "approved", "scheduled", "publishing", "published", "rejected", "failed",
)

# What a job can be told about the workspace. Agents read these from the job state.
INPUT_KEYS = (
    "niche", "region", "timezone", "brand_profile", "competitor_accounts",
    "past_posts", "subreddits", "site_url", "music_url",
)


class PipelineError(Exception):
    pass


class JobNotFound(PipelineError):
    pass


class InvalidInput(PipelineError):
    pass


async def create_job(
    services: Services,
    workspace_id: str,
    user_id: str,
    *,
    topic: str | None,
    platforms: list[str],
    inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    for platform in platforms:
        services.integrations.resolve_name(platform)  # raises for unknown platforms
    unknown = set(inputs or {}) - set(INPUT_KEYS)
    if unknown:
        raise InvalidInput(f"Unknown inputs: {', '.join(sorted(unknown))}. Allowed: {', '.join(INPUT_KEYS)}")
    now = time.time()
    job = {
        "id": new_id("job"),
        "workspace_id": workspace_id,
        "created_by": user_id,
        "topic": topic,
        "platforms": platforms,
        "status": "queued",
        "state": dict(inputs or {}),  # pipeline state the agents read and write
        "history": [{"at": now, "status": "queued", "note": "job created"}],
        "created_at": now,
        "updated_at": now,
    }
    await services.store.create_job(job)
    await enqueue(services, "run_pipeline_job", job_id=job["id"])
    return job


async def set_status(services: Services, job_id: str, status: str, note: str = "", **fields: Any) -> dict[str, Any]:
    if status not in STATUSES:
        raise PipelineError(f"Unknown status '{status}'")
    job = await services.store.get_job(job_id)
    if not job:
        raise JobNotFound(f"Job {job_id} not found")
    history = job["history"] + [{"at": time.time(), "status": status, "note": note}]
    return await services.store.update_job(job_id, status=status, history=history, **fields)


async def get_job(services: Services, workspace_id: str, job_id: str) -> dict[str, Any]:
    job = await services.store.get_job(job_id)
    if not job or job["workspace_id"] != workspace_id:
        raise JobNotFound("Job not found")
    return job
