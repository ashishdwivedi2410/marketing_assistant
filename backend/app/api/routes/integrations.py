"""Integrations page: connect YouTube, Instagram, TikTok, Shopify and the rest."""

from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, status
from fastapi.responses import RedirectResponse

from app.api.deps import current_user, get_services
from app.integrations.base import IntegrationError
from app.services import integration_service
from app.services.container import Services

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("")
async def list_integrations(services: Services = Depends(get_services), user: dict = Depends(current_user)) -> list[dict[str, Any]]:
    return await integration_service.list_integrations(services, user["workspace_id"])


@router.get("/{name}/connect")
async def connect(name: str, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> dict[str, str]:
    """Returns the platform's login page URL; the frontend sends the user there."""
    return {"auth_url": await integration_service.start_oauth(services, user["workspace_id"], name)}


@router.get("/{name}/callback", include_in_schema=False)
async def callback(
    name: str, services: Services = Depends(get_services), code: str | None = None, state: str | None = None, error: str | None = None
) -> RedirectResponse:
    """The platform sends the user back here after login; then we send them to the frontend."""
    base = f"{services.settings.frontend_url.rstrip('/')}/integrations"
    if error or not code or not state:
        return RedirectResponse(f"{base}?{urlencode({'error': error or 'login cancelled', 'integration': name})}")
    try:
        result = await integration_service.finish_oauth(services, name, code, state)
    except IntegrationError as exc:
        return RedirectResponse(f"{base}?{urlencode({'error': str(exc), 'integration': name})}")
    return RedirectResponse(f"{base}?{urlencode({'connected': result['integration']})}")


@router.put("/{name}/credentials", status_code=status.HTTP_204_NO_CONTENT)
async def save_credentials(
    name: str, fields: dict[str, str], services: Services = Depends(get_services), user: dict = Depends(current_user)
) -> None:
    """For key-based integrations (Shopify, WooCommerce)."""
    await integration_service.save_credentials(services, user["workspace_id"], name, fields)


@router.delete("/{name}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect(name: str, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> None:
    await integration_service.disconnect(services, user["workspace_id"], name)
