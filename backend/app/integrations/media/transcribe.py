"""Speech-to-text with word timings, for burned-in captions.

Env: OPENAI_API_KEY and OPENAI_TRANSCRIBE_MODEL (pick an OpenAI transcription
model that returns word timestamps). Used by the Captions agent.
"""

from __future__ import annotations

from typing import Any

import openai
from openai import AsyncOpenAI

from app.integrations.base import Integration, IntegrationError


class Transcribe(Integration):
    name = "media.transcribe"
    display_name = "Transcription (OpenAI)"
    auth = "app"
    required_settings = ("openai_api_key", "openai_transcribe_model")
    docs_url = "https://platform.openai.com/docs/guides/speech-to-text"

    def __init__(self, settings, http=None, client: AsyncOpenAI | None = None):
        super().__init__(settings, http)
        self._client = client

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            self.require_configured()
            self._client = AsyncOpenAI(api_key=self.settings.openai_api_key)
        return self._client

    async def transcribe(self, audio: bytes, *, filename: str = "audio.mp3", language: str | None = None) -> dict[str, Any]:
        """Returns {"text": ..., "words": [{"word", "start", "end"}, ...]}."""
        kwargs: dict[str, Any] = {
            "model": self.settings.openai_transcribe_model,
            "file": (filename, audio),
            "response_format": "verbose_json",
            "timestamp_granularities": ["word"],
        }
        if language:
            kwargs["language"] = language
        try:
            result = await self.client.audio.transcriptions.create(**kwargs)
        except openai.OpenAIError as exc:
            raise IntegrationError(f"Transcription failed: {exc}") from exc
        words = [{"word": w.word, "start": w.start, "end": w.end} for w in (getattr(result, "words", None) or [])]
        return {"text": result.text, "words": words}
