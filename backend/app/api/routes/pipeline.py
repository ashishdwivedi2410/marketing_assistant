"""Start a post through the pipeline and follow its progress."""

from typing import Any

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from app.api.deps import current_user, get_services
from app.services import pipeline_service
from app.services.container import Services

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


class JobIn(BaseModel):
    topic: str | None = Field(default=None, max_length=500, description="Optional: leave empty to let the Researcher pick")
    platforms: list[str] = Field(min_length=1, examples=[["youtube", "instagram"]])
    inputs: dict[str, Any] | None = Field(
        default=None,
        description="Workspace details for the agents: niche, region, timezone, brand_profile, "
        "competitor_accounts, past_posts, subreddits, site_url, music_url",
        examples=[{"niche": "home fitness", "region": "IN", "timezone": "Asia/Kolkata",
                   "competitor_accounts": {"youtube": ["UCxxxxxxxx"]}}],
    )


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
async def create_job(body: JobIn, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> dict[str, Any]:
    return await pipeline_service.create_job(
        services, user["workspace_id"], user["id"], topic=body.topic, platforms=body.platforms, inputs=body.inputs
    )


@router.get("/jobs")
async def list_jobs(
    status_filter: str | None = None, services: Services = Depends(get_services), user: dict = Depends(current_user)
) -> list[dict[str, Any]]:
    return await services.store.list_jobs(user["workspace_id"], status=status_filter)


@router.get("/jobs/{job_id}")
async def get_job(job_id: str, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> dict[str, Any]:
    return await pipeline_service.get_job(services, user["workspace_id"], job_id)


@router.get("/jobs/{job_id}/agent-runs")
async def agent_runs(job_id: str, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> list[dict[str, Any]]:
    """Every agent run for this job, in order (for the Pipeline and Agents pages)."""
    await pipeline_service.get_job(services, user["workspace_id"], job_id)  # 404 if not yours
    return await services.store.list_agent_runs(job_id)
