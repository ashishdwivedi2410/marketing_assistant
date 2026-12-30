"""GPT models from OpenAI, through the Responses API.

Env: OPENAI_API_KEY, OPENAI_MODEL (default model when an agent doesn't pick one).
"""

from __future__ import annotations

from typing import Any

import openai
from openai import AsyncOpenAI

from app.core.config import Settings
from app.llm.base import ProviderError, ProviderNotConfigured, TextProvider, TextRequest, TextResult, Usage


class GPTProvider(TextProvider):
    name = "gpt"
    display_name = "GPT (OpenAI)"

    def __init__(self, settings: Settings, client: AsyncOpenAI | None = None):
        super().__init__(settings)
        self._client = client

    def is_configured(self) -> bool:
        return self._client is not None or bool(self.settings.openai_api_key)

    @property
    def default_model(self) -> str:
        return self.settings.openai_model

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not self.settings.openai_api_key:
                raise ProviderNotConfigured(self.name, "OPENAI_API_KEY")
            self._client = AsyncOpenAI(api_key=self.settings.openai_api_key, timeout=self.settings.llm_timeout_seconds)
        return self._client

    async def generate(self, request: TextRequest) -> TextResult:
        model = self.resolve_model(request.model)
        kwargs: dict[str, Any] = {
            "model": model,
            "input": [{"role": m.role, "content": m.content} for m in request.messages],
            "max_output_tokens": request.max_tokens,
        }
        if request.system:
            kwargs["instructions"] = request.system
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature

        try:
            response = await self._create(kwargs)
        except openai.OpenAIError as exc:
            raise ProviderError(self.name, str(exc)) from exc

        usage = getattr(response, "usage", None)
        return TextResult(
            text=response.output_text or "",
            provider=self.name,
            model=getattr(response, "model", None) or model,
            usage=Usage(
                input_tokens=getattr(usage, "input_tokens", 0) or 0,
                output_tokens=getattr(usage, "output_tokens", 0) or 0,
            ),
        )

    async def _create(self, kwargs: dict[str, Any]) -> Any:
        try:
            return await self.client.responses.create(**kwargs)
        except openai.BadRequestError as exc:
            # Reasoning models reject `temperature`; retry once without it.
            if "temperature" in kwargs and "temperature" in str(exc).lower():
                kwargs = {k: v for k, v in kwargs.items() if k != "temperature"}
                return await self.client.responses.create(**kwargs)
            raise
