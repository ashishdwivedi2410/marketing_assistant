"""Numbers for the Analytics page: model usage and cost, and post performance."""

from __future__ import annotations

from typing import Any

from app.services.container import Services


async def model_usage(services: Services, workspace_id: str) -> dict[str, Any]:
    return await services.costs.summary(workspace_id)


async def post_metrics(services: Services, workspace_id: str) -> list[dict[str, Any]]:
    return await services.store.list_metrics(workspace_id)
