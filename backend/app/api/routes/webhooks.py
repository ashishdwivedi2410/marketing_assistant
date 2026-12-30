"""Incoming notifications from platforms (Meta, TikTok, Runway...)."""

import hashlib
import hmac
import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import PlainTextResponse

from app.api.deps import get_services
from app.services.container import Services

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.get("/meta", response_class=PlainTextResponse)
async def meta_verify(request: Request, services: Services = Depends(get_services)) -> str:
    """Meta calls this once when you add the webhook URL in the app dashboard."""
    params = request.query_params
    token = services.settings.meta_webhook_verify_token
    if params.get("hub.mode") == "subscribe" and token and params.get("hub.verify_token") == token:
        return params.get("hub.challenge", "")
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Verification failed")


@router.post("/{provider}", status_code=status.HTTP_200_OK)
async def receive(provider: str, request: Request, services: Services = Depends(get_services)) -> dict[str, bool]:
    body = await request.body()
    if provider == "meta" and services.settings.meta_app_secret:
        expected = "sha256=" + hmac.new(services.settings.meta_app_secret.encode(), body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, request.headers.get("X-Hub-Signature-256", "")):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bad signature")
    try:
        payload = json.loads(body or b"{}")
    except json.JSONDecodeError:
        payload = {"raw": body.decode(errors="replace")}
    await services.store.add_event(provider, payload)
    return {"received": True}
