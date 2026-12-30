"""The router picks the right provider per agent and falls back when one fails."""

import pytest
from app.llm.base import TextRequest
from app.llm.router import AllProvidersFailed, ModelChoice

from tests.conftest import FakeText


def install(services, **providers):
    for name, provider in providers.items():
        services.providers.register("text", name, provider)


async def test_uses_main_provider_and_logs_usage(services, settings):
    claude, gpt = FakeText(settings, "claude"), FakeText(settings, "gpt")
    install(services, claude=claude, gpt=gpt)

    result = await services.router.generate_text(
        "writer_agent", TextRequest.from_prompt("hi"), ModelChoice("claude", "gpt"), workspace_id="ws1"
    )

    assert result.provider == "claude"
    assert len(claude.calls) == 1 and not gpt.calls
    usage = await services.store.list_usage("ws1")
    assert usage[0]["agent"] == "writer_agent" and usage[0]["ok"] and usage[0]["input_tokens"] == 10


async def test_falls_back_when_main_provider_fails(services, settings):
    install(services, claude=FakeText(settings, "claude", fail=True), gpt=FakeText(settings, "gpt"))

    result = await services.router.generate_text(
        "writer_agent", TextRequest.from_prompt("hi"), ModelChoice("claude", "gpt"), workspace_id="ws1"
    )

    assert result.provider == "gpt"
    rows = await services.store.list_usage("ws1")
    assert [(r["provider"], r["ok"]) for r in rows] == [("claude", False), ("gpt", True)]


async def test_skips_provider_without_api_key(services, settings):
    claude = FakeText(settings, "claude", configured=False)
    install(services, claude=claude, gpt=FakeText(settings, "gpt"))

    result = await services.router.generate_text("writer_agent", TextRequest.from_prompt("hi"), ModelChoice("claude", "gpt"))

    assert result.provider == "gpt" and not claude.calls


async def test_falls_back_on_timeout(services, settings):
    install(services, claude=FakeText(settings, "claude", delay=1), gpt=FakeText(settings, "gpt"))
    services.router.timeout = 0.05

    result = await services.router.generate_text("writer_agent", TextRequest.from_prompt("hi"), ModelChoice("claude", "gpt"))

    assert result.provider == "gpt"


async def test_raises_when_every_provider_fails(services, settings):
    install(services, claude=FakeText(settings, "claude", fail=True), gpt=FakeText(settings, "gpt", fail=True))

    with pytest.raises(AllProvidersFailed) as error:
        await services.router.generate_text("writer_agent", TextRequest.from_prompt("hi"), ModelChoice("claude", "gpt"))
    assert len(error.value.errors) == 2


async def test_saved_settings_override_the_default(services, settings):
    gemini, gpt = FakeText(settings, "gemini"), FakeText(settings, "gpt")
    install(services, claude=FakeText(settings, "claude"), gemini=gemini, gpt=gpt)
    await services.store.set_agent_llm("ws1", "writer_agent", {"provider": "gemini", "model": "gemini-special", "temperature": 0.2})

    result = await services.router.generate_text(
        "writer_agent", TextRequest.from_prompt("hi"), ModelChoice("claude", "gpt"), workspace_id="ws1"
    )

    assert result.provider == "gemini" and result.model == "gemini-special"
    assert gemini.calls[0].temperature == 0.2


async def test_model_override_only_applies_to_main_provider(services, settings):
    gpt = FakeText(settings, "gpt")
    install(services, claude=FakeText(settings, "claude", fail=True), gpt=gpt)

    result = await services.router.generate_text(
        "writer_agent", TextRequest.from_prompt("hi"), ModelChoice("claude", "gpt", model="claude-special")
    )

    assert result.provider == "gpt"
    assert gpt.calls[0].model is None and result.model == "gpt-default"


async def test_cost_estimate_uses_price_table(services, settings):
    install(services, claude=FakeText(settings, "claude"))
    services.costs.prices = {"claude:claude-default": {"input_per_million": 1_000_000, "output_per_million": 2_000_000}}

    await services.router.generate_text("writer_agent", TextRequest.from_prompt("hi"), ModelChoice("claude"), workspace_id="ws1")

    row = (await services.store.list_usage("ws1"))[0]
    assert row["cost_usd"] == 10 * 1 + 5 * 2
    summary = await services.costs.summary("ws1")
    assert summary["by_agent"]["writer_agent"]["calls"] == 1
