"""Which model each agent uses, as chosen on the Settings page."""

from __future__ import annotations

from typing import Any

from app.llm.base import TextRequest
from app.services.agent_catalog import AGENTS, get_agent
from app.services.container import Services


class SettingsError(Exception):
    pass


async def list_agent_models(services: Services, workspace_id: str) -> list[dict[str, Any]]:
    overrides = await services.store.list_agent_llm(workspace_id)
    rows = []
    for key, agent in AGENTS.items():
        override = overrides.get(key)
        effective = {**(agent["default"] or {}), **{k: v for k, v in (override or {}).items() if v is not None}}
        rows.append({**agent, "override": override, "effective": effective if agent["uses_llm"] else None})
    return rows


async def set_agent_model(services: Services, workspace_id: str, agent_key: str, choice: dict[str, Any]) -> dict[str, Any]:
    agent = get_agent(agent_key)
    if not agent:
        raise SettingsError(f"Unknown agent '{agent_key}'")
    if not agent["uses_llm"]:
        raise SettingsError(f"{agent['name']} doesn't use an AI model")
    kind = agent["kind"]
    for field in ("provider", "fallback"):
        name = choice.get(field)
        if name and name not in services.providers.names(kind):
            allowed = ", ".join(services.providers.names(kind))
            raise SettingsError(f"{field} '{name}' is not a {kind} provider. Pick one of: {allowed}")
    clean = {k: choice.get(k) for k in ("provider", "fallback", "model", "temperature")}
    await services.store.set_agent_llm(workspace_id, agent_key, clean)
    return clean


async def reset_agent_model(services: Services, workspace_id: str, agent_key: str) -> None:
    await services.store.delete_agent_llm(workspace_id, agent_key)


async def test_text_provider(services: Services, provider: str, prompt: str, model: str | None) -> dict[str, Any]:
    """Send one prompt straight to a text provider (no fallback) to check its key works."""
    if provider not in services.providers.names("text"):
        raise SettingsError(f"'{provider}' is not a text provider")
    impl = services.providers.text(provider)
    if not impl.is_configured():
        raise SettingsError(f"{impl.display_name} has no API key set")
    result = await impl.generate(TextRequest.from_prompt(prompt, model=model, max_tokens=300))
    return {"provider": result.provider, "model": result.model, "text": result.text, "citations": result.citations}
