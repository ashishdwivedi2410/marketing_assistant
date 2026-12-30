"""The 30 agents, for the Agents page."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import current_user, get_services
from app.services import settings_service
from app.services.agent_catalog import TEAMS
from app.services.container import Services

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("")
async def list_agents(services: Services = Depends(get_services), user: dict = Depends(current_user)) -> dict[str, Any]:
    agents = await settings_service.list_agent_models(services, user["workspace_id"])
    return {"teams": TEAMS, "agents": agents}


@router.get("/{agent}")
async def get_agent(agent: str, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> dict[str, Any]:
    for row in await settings_service.list_agent_models(services, user["workspace_id"]):
        if row["key"] == agent:
            return row
    raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown agent '{agent}'")
