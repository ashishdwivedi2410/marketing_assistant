"""GPT Image models from OpenAI, through the Images API.

Env: OPENAI_API_KEY, OPENAI_IMAGE_MODEL.
"""

from __future__ import annotations

import base64

import openai
from openai import AsyncOpenAI

from app.core.config import Settings
from app.llm.base import ImageProvider, ImageRequest, ImageResult, ProviderError, ProviderNotConfigured


class GPTImageProvider(ImageProvider):
    name = "gpt-image"
    display_name = "GPT Image (OpenAI)"

    def __init__(self, settings: Settings, client: AsyncOpenAI | None = None):
        super().__init__(settings)
        self._client = client

    def is_configured(self) -> bool:
        return self._client is not None or bool(self.settings.openai_api_key)

    @property
    def default_model(self) -> str:
        return self.settings.openai_image_model

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not self.settings.openai_api_key:
                raise ProviderNotConfigured(self.name, "OPENAI_API_KEY")
            self._client = AsyncOpenAI(api_key=self.settings.openai_api_key, timeout=self.settings.llm_timeout_seconds)
        return self._client

    async def generate(self, request: ImageRequest) -> ImageResult:
        model = self.resolve_model(request.model)
        try:
            response = await self.client.images.generate(model=model, prompt=request.prompt, size=request.size, n=1)
        except openai.OpenAIError as exc:
            raise ProviderError(self.name, str(exc)) from exc

        images = [base64.b64decode(item.b64_json) for item in (response.data or []) if getattr(item, "b64_json", None)]
        if not images:
            raise ProviderError(self.name, "no image returned")
        return ImageResult(images=images, mime_type="image/png", provider=self.name, model=model)
