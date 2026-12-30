"""Gemini image models ("Nano Banana") from Google, through the Gemini API.

Env: GEMINI_API_KEY, GEMINI_IMAGE_MODEL.
"""

from __future__ import annotations

from math import gcd

from google import genai
from google.genai import errors, types

from app.core.config import Settings
from app.llm.base import ImageProvider, ImageRequest, ImageResult, ProviderError, ProviderNotConfigured


def size_to_aspect_ratio(size: str) -> str | None:
    """'1024x1536' -> '2:3'. Returns None if the size isn't WIDTHxHEIGHT."""
    try:
        width, height = (int(v) for v in size.lower().split("x"))
    except ValueError:
        return None
    d = gcd(width, height)
    return f"{width // d}:{height // d}"


class GeminiImageProvider(ImageProvider):
    name = "gemini-image"
    display_name = "Gemini Image (Google)"

    def __init__(self, settings: Settings, client: genai.Client | None = None):
        super().__init__(settings)
        self._client = client

    def is_configured(self) -> bool:
        return self._client is not None or bool(self.settings.gemini_api_key)

    @property
    def default_model(self) -> str:
        return self.settings.gemini_image_model

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            if not self.settings.gemini_api_key:
                raise ProviderNotConfigured(self.name, "GEMINI_API_KEY")
            self._client = genai.Client(api_key=self.settings.gemini_api_key)
        return self._client

    async def generate(self, request: ImageRequest) -> ImageResult:
        model = self.resolve_model(request.model)
        aspect = size_to_aspect_ratio(request.size)
        config = types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
            image_config=types.ImageConfig(aspect_ratio=aspect) if aspect else None,
        )
        try:
            response = await self.client.aio.models.generate_content(model=model, contents=request.prompt, config=config)
        except errors.APIError as exc:
            raise ProviderError(self.name, str(exc)) from exc

        images: list[bytes] = []
        mime = "image/png"
        for candidate in response.candidates or []:
            for part in (candidate.content.parts if candidate.content else None) or []:
                if part.inline_data and part.inline_data.data:
                    images.append(part.inline_data.data)
                    mime = part.inline_data.mime_type or mime
        if not images:
            raise ProviderError(self.name, "no image returned")
        return ImageResult(images=images, mime_type=mime, provider=self.name, model=model)
