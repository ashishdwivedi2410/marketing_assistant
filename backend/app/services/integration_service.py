"""Connecting and disconnecting a workspace's accounts (YouTube, Instagram, Shopify...)."""

from __future__ import annotations

import secrets
import time
from typing import Any

from app.integrations.base import IntegrationError, OAuthToken
from app.services.container import Services


def redirect_uri(services: Services, name: str) -> str:
    s = services.settings
    return f"{s.public_base_url.rstrip('/')}{s.api_prefix}/integrations/{name}/callback"


async def list_integrations(services: Services, workspace_id: str) -> list[dict[str, Any]]:
    connected = await services.store.list_tokens(workspace_id)
    rows = []
    for integration in services.integrations.all():
        record = connected.get(integration.name)
        rows.append(
            {
                "name": integration.name,
                "display_name": integration.display_name,
                "auth": integration.auth,
                "implemented": integration.implemented,
                "configured": integration.is_configured(),
                "credential_fields": list(integration.credential_fields),
                "connected": record is not None,
                "account_name": record.get("account_name") if record else None,
                "docs_url": integration.docs_url,
            }
        )
    return rows


async def start_oauth(services: Services, workspace_id: str, name: str) -> str:
    integration = services.integrations.get(name)
    if integration.auth != "oauth2":
        raise IntegrationError(f"{integration.display_name} doesn't use a login; send credentials instead")
    integration.require_configured()
    state = secrets.token_urlsafe(24)
    await services.store.save_oauth_state(state, {"workspace_id": workspace_id, "integration": integration.name})
    return integration.authorization_url(state, redirect_uri(services, name))


async def finish_oauth(services: Services, name: str, code: str, state: str) -> dict[str, Any]:
    saved = await services.store.pop_oauth_state(state)
    integration = services.integrations.get(name)
    if not saved or saved["integration"] != integration.name:
        raise IntegrationError("Login link expired or invalid; please connect again")
    token = await integration.exchange_code(code, redirect_uri(services, name))
    await _save_token(services, saved["workspace_id"], integration.name, token)
    return {"workspace_id": saved["workspace_id"], "integration": integration.name, "account_name": token.account_name}


async def save_credentials(services: Services, workspace_id: str, name: str, fields: dict[str, str]) -> None:
    integration = services.integrations.get(name)
    if integration.auth != "credentials":
        raise IntegrationError(f"{integration.display_name} connects with a login, not credentials")
    missing = [f for f in integration.credential_fields if not fields.get(f)]
    if missing:
        raise IntegrationError(f"Missing: {', '.join(missing)}")
    clean = {f: fields[f] for f in integration.credential_fields}
    await services.store.save_token(
        workspace_id,
        integration.name,
        {"secret": services.cipher.encrypt(clean), "account_name": clean.get("shop_domain") or clean.get("site_url"), "connected_at": time.time()},
    )


async def disconnect(services: Services, workspace_id: str, name: str) -> None:
    await services.store.delete_token(workspace_id, services.integrations.resolve_name(name))


async def get_token(services: Services, workspace_id: str, name: str) -> OAuthToken:
    """The workspace's login for an integration, refreshed if it has expired."""
    full = services.integrations.resolve_name(name)
    record = await services.store.get_token(workspace_id, full)
    if not record:
        raise IntegrationError(f"{full} is not connected for this workspace")
    token = OAuthToken.from_dict(services.cipher.decrypt(record["secret"]))
    if token.expired():
        token = await services.integrations.get(full).refresh(token)
        await _save_token(services, workspace_id, full, token)
    return token


async def get_credentials(services: Services, workspace_id: str, name: str) -> dict[str, str]:
    full = services.integrations.resolve_name(name)
    record = await services.store.get_token(workspace_id, full)
    if not record:
        raise IntegrationError(f"{full} is not connected for this workspace")
    return services.cipher.decrypt(record["secret"])


async def _save_token(services: Services, workspace_id: str, name: str, token: OAuthToken) -> None:
    await services.store.save_token(
        workspace_id,
        name,
        {"secret": services.cipher.encrypt(token.to_dict()), "account_name": token.account_name, "connected_at": time.time()},
    )
