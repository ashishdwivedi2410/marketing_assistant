"""Settings page: which AI providers have keys, and which model each agent uses."""

from typing import Any

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from app.api.deps import current_user, get_services
from app.services import settings_service
from app.services.container import Services

router = APIRouter(prefix="/settings", tags=["settings"])


class AgentModelIn(BaseModel):
    provider: str | None = None
    fallback: str | None = None
    model: str | None = None
    temperature: float | None = Field(default=None, ge=0, le=2)


class ProviderTestIn(BaseModel):
    provider: str
    prompt: str = "Reply with one short sentence confirming you work."
    model: str | None = None


@router.get("/llm/providers")
async def providers(services: Services = Depends(get_services), _: dict = Depends(current_user)) -> list[dict[str, Any]]:
    return services.providers.catalog()


@router.post("/llm/test")
async def test_provider(
    body: ProviderTestIn, services: Services = Depends(get_services), _: dict = Depends(current_user)
) -> dict[str, Any]:
    return await settings_service.test_text_provider(services, body.provider, body.prompt, body.model)


@router.get("/agents/llm")
async def agent_models(services: Services = Depends(get_services), user: dict = Depends(current_user)) -> list[dict[str, Any]]:
    return await settings_service.list_agent_models(services, user["workspace_id"])


@router.put("/agents/{agent}/llm")
async def set_agent_model(
    agent: str, body: AgentModelIn, services: Services = Depends(get_services), user: dict = Depends(current_user)
) -> dict[str, Any]:
    return await settings_service.set_agent_model(services, user["workspace_id"], agent, body.model_dump())


@router.delete("/agents/{agent}/llm", status_code=status.HTTP_204_NO_CONTENT)
async def reset_agent_model(agent: str, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> None:
    await settings_service.reset_agent_model(services, user["workspace_id"], agent)
