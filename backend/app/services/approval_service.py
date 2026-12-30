"""The human step: nothing is posted until a person approves it."""

from __future__ import annotations

from typing import Any

from app.services.container import Services
from app.services.pipeline_service import PipelineError, get_job, set_status
from app.workers.queue import enqueue


async def queue(services: Services, workspace_id: str) -> list[dict[str, Any]]:
    return await services.store.list_jobs(workspace_id, status="awaiting_approval")


async def _awaiting(services: Services, workspace_id: str, job_id: str) -> dict[str, Any]:
    job = await get_job(services, workspace_id, job_id)
    if job["status"] != "awaiting_approval":
        raise PipelineError(f"Job is '{job['status']}', not waiting for approval")
    return job


async def approve(services: Services, workspace_id: str, job_id: str, user_id: str) -> dict[str, Any]:
    await _awaiting(services, workspace_id, job_id)
    job = await set_status(services, job_id, "approved", f"approved by {user_id}", state={"approval_status": "approved"})
    await enqueue(services, "run_pipeline_job", job_id=job_id)  # Schedule -> Uploader -> Analytics
    return job


async def reject(services: Services, workspace_id: str, job_id: str, user_id: str, reason: str) -> dict[str, Any]:
    await _awaiting(services, workspace_id, job_id)
    return await set_status(
        services, job_id, "rejected", f"rejected by {user_id}: {reason}",
        state={"approval_status": "rejected", "reviewer_notes": reason},
    )


async def request_changes(services: Services, workspace_id: str, job_id: str, user_id: str, notes: str) -> dict[str, Any]:
    await _awaiting(services, workspace_id, job_id)
    job = await set_status(
        services, job_id, "changes_requested", f"changes requested by {user_id}",
        state={"approval_status": "changes_requested", "reviewer_notes": notes},
    )
    await enqueue(services, "run_pipeline_job", job_id=job_id)  # the Fixes agent picks it up
    return job
