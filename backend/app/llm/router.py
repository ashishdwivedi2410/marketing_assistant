"""Picks the right model for each agent, and falls back when one fails.

How a call is resolved:
  1. The agent passes its default choice (from its connect.py), e.g. provider="claude", fallback="gpt".
  2. If the user changed that agent on the Settings page, the saved choice wins.
  3. The router calls the provider. If it fails, times out, or has no API key,
     the router tries the fallback provider.
  4. Every call (success or failure) is logged by the cost tracker.

A model override only applies to the main provider: a Claude model name means
nothing to GPT, so the fallback uses its own default model.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import asdict, dataclass, replace
from typing import Any

from app.core.logging import get_logger
from app.llm.base import (
    ImageRequest,
    ImageResult,
    ProviderError,
    ProviderKind,
    TextRequest,
    TextResult,
    VideoJob,
    VideoRequest,
)
from app.llm.cost_tracker import CostTracker
from app.llm.registry import ProviderRegistry

log = get_logger(__name__)


@dataclass
class ModelChoice:
    provider: str
    fallback: str | None = None
    model: str | None = None
    temperature: float | None = None

    def merged_with(self, override: dict[str, Any] | None) -> ModelChoice:
        if not override:
            return self
        values = {k: v for k, v in override.items() if k in ("provider", "fallback", "model", "temperature")}
        return replace(self, **{k: v for k, v in values.items() if v is not None})


class AllProvidersFailed(Exception):
    def __init__(self, agent: str, errors: list[str]):
        super().__init__(f"Agent '{agent}': every provider failed: " + " | ".join(errors))
        self.agent = agent
        self.errors = errors


class LLMRouter:
    def __init__(self, registry: ProviderRegistry, store: Any, cost_tracker: CostTracker, timeout: float = 120.0):
        self.registry = registry
        self.store = store
        self.costs = cost_tracker
        self.timeout = timeout

    # --- public API ------------------------------------------------------

    async def generate_text(
        self, agent: str, request: TextRequest, default: ModelChoice, workspace_id: str | None = None
    ) -> TextResult:
        choice = await self.resolve(agent, "text", default, workspace_id)
        if request.temperature is None and choice.temperature is not None:
            request = replace(request, temperature=choice.temperature)

        async def call(name: str, model: str | None) -> TextResult:
            return await self.registry.text(name).generate(replace(request, model=model))

        result: TextResult = await self._run(agent, "text", choice, workspace_id, call, request.model)
        await self.costs.record(
            workspace_id=workspace_id, agent=agent, kind="text", provider=result.provider,
            model=result.model, usage=result.usage, ok=True,
        )
        return result

    async def generate_image(
        self, agent: str, request: ImageRequest, default: ModelChoice, workspace_id: str | None = None
    ) -> ImageResult:
        choice = await self.resolve(agent, "image", default, workspace_id)

        async def call(name: str, model: str | None) -> ImageResult:
            return await self.registry.image(name).generate(replace(request, model=model))

        result: ImageResult = await self._run(agent, "image", choice, workspace_id, call, request.model)
        await self.costs.record(
            workspace_id=workspace_id, agent=agent, kind="image", provider=result.provider,
            model=result.model, units={"images": len(result.images)}, ok=True,
        )
        return result

    async def start_video(
        self, agent: str, request: VideoRequest, default: ModelChoice, workspace_id: str | None = None
    ) -> VideoJob:
        choice = await self.resolve(agent, "video", default, workspace_id)

        async def call(name: str, model: str | None) -> VideoJob:
            return await self.registry.video(name).start(replace(request, model=model))

        job: VideoJob = await self._run(agent, "video", choice, workspace_id, call, request.model)
        await self.costs.record(
            workspace_id=workspace_id, agent=agent, kind="video", provider=job.provider,
            model=job.model, units={"seconds": request.duration_seconds}, ok=True,
        )
        return job

    async def video_status(self, provider: str, job_id: str, model: str) -> VideoJob:
        return await self.registry.video(provider).status(job_id, model)

    async def resolve(
        self, agent: str, kind: ProviderKind, default: ModelChoice, workspace_id: str | None
    ) -> ModelChoice:
        override = await self.store.get_agent_llm(workspace_id, agent) if workspace_id else None
        return default.merged_with(override)

    # --- internals -------------------------------------------------------

    async def _run(self, agent, kind, choice: ModelChoice, workspace_id, call, request_model):
        chain = [choice.provider]
        if choice.fallback and choice.fallback != choice.provider:
            chain.append(choice.fallback)

        errors: list[str] = []
        for index, name in enumerate(chain):
            provider = self.registry.get(kind, name)
            if not provider.is_configured():
                errors.append(f"{name}: no API key set")
                continue
            # Model override (request first, then saved choice) only for the main provider.
            model = (request_model or choice.model) if index == 0 else None
            started = time.perf_counter()
            try:
                return await asyncio.wait_for(call(name, model), timeout=self.timeout)
            except Exception as exc:  # noqa: BLE001 - any failure means: try the fallback
                message = "timed out" if isinstance(exc, asyncio.TimeoutError) else str(exc)
                log.warning("agent=%s %s provider %s failed: %s", agent, kind, name, message, exc_info=not isinstance(exc, (ProviderError, asyncio.TimeoutError)))
                errors.append(f"{name}: {message}")
                await self.costs.record(
                    workspace_id=workspace_id, agent=agent, kind=kind, provider=name,
                    model=model or provider.default_model, ok=False, error=message,
                    latency_ms=int((time.perf_counter() - started) * 1000),
                )
        raise AllProvidersFailed(agent, errors)


def choice_to_dict(choice: ModelChoice) -> dict[str, Any]:
    return asdict(choice)
