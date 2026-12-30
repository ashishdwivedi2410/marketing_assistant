"""Perplexity, through its Agent API (web search with sources).

Perplexity's Agent API is OpenAI-compatible, so this uses the OpenAI SDK with
Perplexity's base URL. Every answer comes back with the source URLs it used,
which the Trends, Keywords and Fact Check agents rely on.

Env: PERPLEXITY_API_KEY, PERPLEXITY_PRESET (default "fast"), PERPLEXITY_MODEL (optional).
If a model is set (by an agent or PERPLEXITY_MODEL) it is used; otherwise the preset is.
"""

from __future__ import annotations

from typing import Any

import openai
from openai import AsyncOpenAI

from app.core.config import Settings
from app.llm.base import ProviderError, ProviderNotConfigured, TextProvider, TextRequest, TextResult, Usage

BASE_URL = "https://api.perplexity.ai/v1"


class PerplexityProvider(TextProvider):
    name = "perplexity"
    display_name = "Perplexity"

    def __init__(self, settings: Settings, client: AsyncOpenAI | None = None):
        super().__init__(settings)
        self._client = client

    def is_configured(self) -> bool:
        return self._client is not None or bool(self.settings.perplexity_api_key)

    @property
    def default_model(self) -> str:
        return self.settings.perplexity_model or f"preset:{self.settings.perplexity_preset}"

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not self.settings.perplexity_api_key:
                raise ProviderNotConfigured(self.name, "PERPLEXITY_API_KEY")
            self._client = AsyncOpenAI(
                api_key=self.settings.perplexity_api_key, base_url=BASE_URL, timeout=self.settings.llm_timeout_seconds
            )
        return self._client

    async def generate(self, request: TextRequest) -> TextResult:
        model = self.resolve_model(request.model)
        kwargs: dict[str, Any] = {
            "input": [{"role": m.role, "content": m.content} for m in request.messages],
            "max_output_tokens": request.max_tokens,
        }
        if model.startswith("preset:"):
            kwargs["extra_body"] = {"preset": model.removeprefix("preset:")}
        else:
            kwargs["model"] = model
        if request.system:
            kwargs["instructions"] = request.system

        try:
            response = await self.client.responses.create(**kwargs)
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
            citations=extract_urls(response),
        )


def extract_urls(response: Any) -> list[str]:
    """Collect source URLs from anywhere in the response (annotations, search results, citations)."""
    data = response.model_dump() if hasattr(response, "model_dump") else response
    found: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "url" and isinstance(value, str) and value.startswith("http"):
                    found.append(value)
                elif key == "citations" and isinstance(value, list):
                    found.extend(v for v in value if isinstance(v, str) and v.startswith("http"))
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(data)
    return list(dict.fromkeys(found))  # dedupe, keep order
