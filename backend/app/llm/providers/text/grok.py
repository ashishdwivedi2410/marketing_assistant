"""Grok (xAI), with live X and web search.

xAI's Responses API is OpenAI-compatible, so this uses the OpenAI SDK with xAI's
base URL. While it answers, Grok can search X posts and the web. The Trends agent
uses that to see what's rising on X, and the 24h Watch agent to read competitors'
latest X posts.

Env: XAI_API_KEY, GROK_MODEL (default "grok-4.7"), XAI_BASE_URL, GROK_SEARCH.

Search is set per call with TextRequest.search:
  None                        the GROK_SEARCH default ("x,web": Grok may use both)
  {}                          no search
  {"x": {...}, "web": {...}}  only these tools, with these options:
    x:   allowed_x_handles or excluded_x_handles (up to 20, "@" optional),
         from_date / to_date ("YYYY-MM-DD", to_date not included),
         enable_image_understanding, enable_video_understanding
    web: allowed_domains or excluded_domains (up to 5)
Grok decides when to search. X search is billed per post fetched, on top of tokens.
"""

from __future__ import annotations

from typing import Any

import openai
from openai import AsyncOpenAI

from app.core.config import Settings
from app.llm.base import ProviderError, ProviderNotConfigured, TextProvider, TextRequest, TextResult, Usage
from app.llm.providers.text.perplexity import extract_urls

X_OPTIONS = ("allowed_x_handles", "excluded_x_handles", "from_date", "to_date",
             "enable_image_understanding", "enable_video_understanding")
MAX_HANDLES = 20
MAX_DOMAINS = 5


class GrokProvider(TextProvider):
    name = "grok"
    display_name = "Grok (xAI)"

    def __init__(self, settings: Settings, client: AsyncOpenAI | None = None):
        super().__init__(settings)
        self._client = client

    def is_configured(self) -> bool:
        return self._client is not None or bool(self.settings.xai_api_key)

    @property
    def default_model(self) -> str:
        return self.settings.grok_model

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not self.settings.xai_api_key:
                raise ProviderNotConfigured(self.name, "XAI_API_KEY")
            self._client = AsyncOpenAI(
                api_key=self.settings.xai_api_key, base_url=self.settings.xai_base_url,
                timeout=self.settings.llm_timeout_seconds,
            )
        return self._client

    async def generate(self, request: TextRequest) -> TextResult:
        model = self.resolve_model(request.model)
        messages = [{"role": "system", "content": request.system}] if request.system else []
        messages += [{"role": m.role, "content": m.content} for m in request.messages]
        kwargs: dict[str, Any] = {"model": model, "input": messages, "max_output_tokens": request.max_tokens}
        tools = search_tools(request.search, self.settings.grok_search)
        if tools:
            kwargs["tools"] = tools
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature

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


def search_tools(search: dict[str, Any] | None, default: str) -> list[dict[str, Any]]:
    """Turns TextRequest.search into xAI's tool list."""
    if search is None:
        search = {name.strip(): {} for name in default.split(",") if name.strip()}
    tools: list[dict[str, Any]] = []

    if "x" in search:
        options = {k: v for k, v in (search["x"] or {}).items() if k in X_OPTIONS and v not in (None, "", [])}
        for key in ("allowed_x_handles", "excluded_x_handles"):
            if key in options:
                options[key] = [str(h).strip().lstrip("@") for h in options[key] if str(h).strip()][:MAX_HANDLES]
        if options.get("allowed_x_handles"):
            options.pop("excluded_x_handles", None)  # xAI doesn't allow both
        tools.append({"type": "x_search", **options})

    if "web" in search:
        web = search["web"] or {}
        filters = {k: list(web[k])[:MAX_DOMAINS] for k in ("allowed_domains", "excluded_domains") if web.get(k)}
        if filters.get("allowed_domains"):
            filters.pop("excluded_domains", None)
        tools.append({"type": "web_search", **({"filters": filters} if filters else {})})

    return tools
