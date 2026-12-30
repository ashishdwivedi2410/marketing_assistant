"""Analytics page: what each agent's model calls cost, and how posts perform."""

from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import current_user, get_services
from app.services import analytics_service
from app.services.container import Services

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/usage")
async def usage(services: Services = Depends(get_services), user: dict = Depends(current_user)) -> dict[str, Any]:
    return await analytics_service.model_usage(services, user["workspace_id"])


@router.get("/research")
async def research(kind: str | None = None, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> list[dict[str, Any]]:
    """Past research snapshots (trends, keywords, competitors), oldest first."""
    return await services.store.list_research(user["workspace_id"], kind)


@router.get("/posts")
async def posts(services: Services = Depends(get_services), user: dict = Depends(current_user)) -> list[dict[str, Any]]:
    return await analytics_service.post_metrics(services, user["workspace_id"])
