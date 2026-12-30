"""Claude models from Anthropic, through the Messages API.

Env: ANTHROPIC_API_KEY, ANTHROPIC_MODEL.
Note: the current Messages API has no temperature setting, so a request's
temperature is ignored here.
"""

from __future__ import annotations

from typing import Any

import anthropic
from anthropic import AsyncAnthropic

from app.core.config import Settings
from app.llm.base import ProviderError, ProviderNotConfigured, TextProvider, TextRequest, TextResult, Usage


class ClaudeProvider(TextProvider):
    name = "claude"
    display_name = "Claude (Anthropic)"

    def __init__(self, settings: Settings, client: AsyncAnthropic | None = None):
        super().__init__(settings)
        self._client = client

    def is_configured(self) -> bool:
        return self._client is not None or bool(self.settings.anthropic_api_key)

    @property
    def default_model(self) -> str:
        return self.settings.anthropic_model

    @property
    def client(self) -> AsyncAnthropic:
        if self._client is None:
            if not self.settings.anthropic_api_key:
                raise ProviderNotConfigured(self.name, "ANTHROPIC_API_KEY")
            self._client = AsyncAnthropic(
                api_key=self.settings.anthropic_api_key, timeout=self.settings.llm_timeout_seconds
            )
        return self._client

    async def generate(self, request: TextRequest) -> TextResult:
        model = self.resolve_model(request.model)
        system_parts = [request.system] if request.system else []
        system_parts += [m.content for m in request.messages if m.role == "system"]
        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": request.max_tokens,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages if m.role != "system"],
        }
        if system_parts:
            kwargs["system"] = "\n\n".join(system_parts)

        try:
            response = await self.client.messages.create(**kwargs)
        except anthropic.AnthropicError as exc:
            raise ProviderError(self.name, str(exc)) from exc

        text = "".join(block.text for block in response.content if getattr(block, "type", "") == "text")
        return TextResult(
            text=text,
            provider=self.name,
            model=getattr(response, "model", None) or model,
            usage=Usage(
                input_tokens=getattr(response.usage, "input_tokens", 0) or 0,
                output_tokens=getattr(response.usage, "output_tokens", 0) or 0,
            ),
        )
