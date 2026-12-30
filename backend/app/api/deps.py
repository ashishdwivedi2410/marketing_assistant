"""Shared FastAPI dependencies: services, the logged-in user, internal agent calls."""

from __future__ import annotations

import hmac
from typing import Any

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token
from app.services.auth_service import public_user
from app.services.container import Services

bearer = HTTPBearer(auto_error=False)


def get_services(request: Request) -> Services:
    return request.app.state.services


async def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    services: Services = Depends(get_services),
) -> dict[str, Any]:
    if not creds:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in")
    try:
        payload = decode_access_token(services.settings, creds.credentials)
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Login expired or invalid") from exc
    user = await services.store.get_user(payload["sub"])
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User no longer exists")
    return public_user(user)


async def user_or_agent(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    services: Services = Depends(get_services),
) -> dict[str, Any]:
    """Lets ai-agents call /api/llm with X-Internal-Key (and X-Workspace-Id), or a user with their login."""
    key = request.headers.get("X-Internal-Key", "")
    expected = services.settings.internal_api_key
    if key and expected and hmac.compare_digest(key, expected):
        return {"id": "agent", "workspace_id": request.headers.get("X-Workspace-Id"), "internal": True}
    return await current_user(creds, services)
