"""Gemini models from Google, through the Gemini API (google-genai SDK).

Env: GEMINI_API_KEY, GEMINI_MODEL.
"""

from __future__ import annotations

from google import genai
from google.genai import errors, types

from app.core.config import Settings
from app.llm.base import ProviderError, ProviderNotConfigured, TextProvider, TextRequest, TextResult, Usage


class GeminiProvider(TextProvider):
    name = "gemini"
    display_name = "Gemini (Google)"

    def __init__(self, settings: Settings, client: genai.Client | None = None):
        super().__init__(settings)
        self._client = client

    def is_configured(self) -> bool:
        return self._client is not None or bool(self.settings.gemini_api_key)

    @property
    def default_model(self) -> str:
        return self.settings.gemini_model

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            if not self.settings.gemini_api_key:
                raise ProviderNotConfigured(self.name, "GEMINI_API_KEY")
            self._client = genai.Client(api_key=self.settings.gemini_api_key)
        return self._client

    async def generate(self, request: TextRequest) -> TextResult:
        model = self.resolve_model(request.model)
        system_parts = [request.system] if request.system else []
        system_parts += [m.content for m in request.messages if m.role == "system"]
        contents = [
            types.Content(role="model" if m.role == "assistant" else "user", parts=[types.Part(text=m.content)])
            for m in request.messages
            if m.role != "system"
        ]
        config = types.GenerateContentConfig(
            system_instruction="\n\n".join(system_parts) or None,
            temperature=request.temperature,
            max_output_tokens=request.max_tokens,
        )

        try:
            response = await self.client.aio.models.generate_content(model=model, contents=contents, config=config)
        except errors.APIError as exc:
            raise ProviderError(self.name, str(exc)) from exc

        usage = response.usage_metadata
        return TextResult(
            text=response.text or "",
            provider=self.name,
            model=model,
            usage=Usage(
                input_tokens=(usage.prompt_token_count or 0) if usage else 0,
                output_tokens=(usage.candidates_token_count or 0) if usage else 0,
            ),
        )
