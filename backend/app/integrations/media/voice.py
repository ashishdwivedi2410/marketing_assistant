"""Voiceover: turns script text into speech.

ElevenLabs first. OpenAI is the backup when ElevenLabs has no key or fails.
OpenAI's text-to-speech now runs on its Realtime API (the older /audio/speech
models shut down on 6 January 2027), so the backup opens a short WebSocket
session, sends the script, and collects the audio as a WAV file.

Env: ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID, ELEVENLABS_MODEL;
     OPENAI_API_KEY, OPENAI_VOICE (default "marin"), OPENAI_VOICE_MODEL.
Used by the Voice agent. OpenAI asks apps to tell viewers the voice is AI-generated.
"""

from __future__ import annotations

import asyncio
import base64
import io
import wave
from dataclasses import dataclass
from typing import Any

from app.integrations.base import Integration, IntegrationError, NotConfigured

API = "https://api.elevenlabs.io/v1"
OPENAI_RATE = 24000  # OpenAI sends 16-bit mono PCM at 24 kHz
READ_EXACTLY = ("Read the user's text aloud exactly as written, word for word. Don't add, skip or change words. "
                "Speak clearly and with energy, like a short-video narrator.")


@dataclass
class Speech:
    audio: bytes
    content_type: str
    extension: str
    provider: str


class Voice(Integration):
    name = "media.voice"
    display_name = "Voice (ElevenLabs, OpenAI backup)"
    auth = "app"
    docs_url = "https://elevenlabs.io/docs/api-reference/text-to-speech"
    openai_timeout_seconds: float = 180

    def __init__(self, settings: Any, http: Any = None, openai_client: Any = None):
        super().__init__(settings, http)
        self._openai = openai_client

    def is_configured(self) -> bool:
        return bool(self.settings.elevenlabs_api_key or self.settings.openai_api_key or self._openai)

    def require_configured(self) -> None:
        if not self.is_configured():
            raise NotConfigured("Voice is not configured: set ELEVENLABS_API_KEY or OPENAI_API_KEY")

    async def speak(self, text: str, *, voice_id: str | None = None) -> Speech:
        """ElevenLabs if it's set up, otherwise (or if it fails) OpenAI."""
        self.require_configured()
        errors: list[str] = []
        if self.settings.elevenlabs_api_key:
            try:
                return Speech(await self.synthesize(text, voice_id=voice_id), "audio/mpeg", "mp3", "elevenlabs")
            except IntegrationError as exc:
                errors.append(f"ElevenLabs: {exc}")
        if self.settings.openai_api_key or self._openai:
            try:
                return Speech(await self.openai_speech(text), "audio/wav", "wav", "openai")
            except IntegrationError as exc:
                errors.append(f"OpenAI: {exc}")
        raise IntegrationError("Voiceover failed. " + " | ".join(errors))

    async def synthesize(self, text: str, *, voice_id: str | None = None, model: str | None = None) -> bytes:
        """ElevenLabs only. Returns MP3 audio bytes."""
        if not self.settings.elevenlabs_api_key:
            raise NotConfigured("ElevenLabs is not configured: set ELEVENLABS_API_KEY")
        voice = voice_id or self.settings.elevenlabs_voice_id
        if not voice:
            raise IntegrationError("no ElevenLabs voice: set ELEVENLABS_VOICE_ID or voice_id in the brand profile")
        response = await self.http.post(
            f"{API}/text-to-speech/{voice}",
            params={"output_format": "mp3_44100_128"},
            headers={"xi-api-key": self.settings.elevenlabs_api_key, "Accept": "audio/mpeg"},
            json={"text": text, "model_id": model or self.settings.elevenlabs_model},
        )
        if response.is_error:
            await self.read_json(response)  # raises with the error body
        return response.content

    async def openai_speech(self, text: str) -> bytes:
        """OpenAI Realtime text-to-speech. Returns WAV audio bytes."""
        try:
            pcm = await asyncio.wait_for(self._openai_pcm(text), timeout=self.openai_timeout_seconds)
        except TimeoutError as exc:
            raise IntegrationError("OpenAI voice timed out") from exc
        except IntegrationError:
            raise
        except Exception as exc:  # network and SDK errors all mean "this voice failed"
            raise IntegrationError(f"OpenAI voice failed: {exc}") from exc

        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(OPENAI_RATE)
            out.writeframes(bytes(pcm))
        return buffer.getvalue()

    async def _openai_pcm(self, text: str) -> bytearray:
        client = self._openai
        if client is None:
            from openai import AsyncOpenAI

            client = self._openai = AsyncOpenAI(api_key=self.settings.openai_api_key)
        pcm = bytearray()
        async with client.realtime.connect(model=self.settings.openai_voice_model) as conn:
            await conn.response.create(response={
                "output_modalities": ["audio"],
                "audio": {"output": {"format": {"type": "audio/pcm", "rate": OPENAI_RATE},
                                     "voice": self.settings.openai_voice}},
                "instructions": READ_EXACTLY,
                "input": [{"type": "message", "role": "user", "content": [{"type": "input_text", "text": text}]}],
            })
            async for event in conn:
                if event.type == "response.output_audio.delta":
                    pcm.extend(base64.b64decode(event.delta))
                elif event.type == "error":
                    raise IntegrationError(getattr(event.error, "message", None) or "OpenAI returned an error")
                elif event.type == "response.done":
                    status = getattr(event.response, "status", None)
                    if status != "completed" or not pcm or len(pcm) % 2:
                        raise IntegrationError(f"OpenAI voice ended early (status: {status})")
                    break
        return pcm
