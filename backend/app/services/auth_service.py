"""Sign up and log in."""

from __future__ import annotations

from typing import Any

from app.core.security import create_access_token, hash_password, verify_password
from app.services.container import Services


class AuthError(Exception):
    pass


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {k: user[k] for k in ("id", "email", "name", "workspace_id")}


async def register(services: Services, email: str, password: str, name: str) -> dict[str, Any]:
    if len(password) < 8:
        raise AuthError("Password must be at least 8 characters")
    try:
        user = await services.store.create_user(email.strip().lower(), hash_password(password), name.strip())
    except ValueError as exc:
        raise AuthError(str(exc)) from exc
    return _session(services, user)


async def login(services: Services, email: str, password: str) -> dict[str, Any]:
    user = await services.store.get_user_by_email(email.strip().lower())
    if not user or not verify_password(password, user["password_hash"]):
        raise AuthError("Wrong email or password")
    return _session(services, user)


def _session(services: Services, user: dict[str, Any]) -> dict[str, Any]:
    token = create_access_token(services.settings, user["id"], {"ws": user["workspace_id"]})
    return {"access_token": token, "token_type": "bearer", "user": public_user(user)}
