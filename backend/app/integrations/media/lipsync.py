"""Lip sync with Sync (sync.so).

Matches a video's mouth movements to a different audio track. The Lip Sync
agent uses it when the presenter clip wasn't made from this exact voiceover:
  - on a fix, when the voiceover changed and the last HeyGen clip is reused
    (much cheaper than a new HeyGen render)
  - when the brand profile points at your own presenter footage
A HeyGen clip made from the current voiceover already matches, so it skips Sync.

Env: SYNC_API_KEY, SYNC_MODEL (default "sync-3"), SYNC_MODE (what to do when
the video and voice have different lengths: bounce, loop, trim, cut_off,
silence, remap; default bounce). Sync fetches both files by link, so they need
public URLs (S3).
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from app.integrations.base import Integration, IntegrationError

API = "https://api.sync.so/v2"
FAILED = {"FAILED", "REJECTED"}


class LipSync(Integration):
    name = "media.lipsync"
    display_name = "Lip sync (Sync)"
    auth = "app"
    required_settings = ("sync_api_key",)
    docs_url = "https://sync.so/docs/api-reference/api/generate-api/create"
    poll_seconds: float = 5
    max_wait_seconds: float = 15 * 60

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.settings.sync_api_key}

    async def start(self, *, video_url: str, audio_url: str) -> str:
        self.require_configured()
        body = {
            "model": self.settings.sync_model,
            "input": [{"type": "video", "url": video_url}, {"type": "audio", "url": audio_url}],
            "options": {"sync_mode": self.settings.sync_mode},
        }
        response = await self.http.post(f"{API}/generate", headers=self._headers(), json=body)
        generation_id = (await self.read_json(response)).get("id")
        if not generation_id:
            raise IntegrationError("Sync didn't return a generation id")
        return generation_id

    async def status(self, generation_id: str) -> dict[str, Any]:
        self.require_configured()
        response = await self.http.get(f"{API}/generate/{generation_id}", headers=self._headers())
        return await self.read_json(response)

    async def sync(self, *, video_url: str, audio_url: str) -> bytes | None:
        """Returns the lip-synced MP4, or None when Sync found nothing to change (no face, for example)."""
        generation_id = await self.start(video_url=video_url, audio_url=audio_url)
        deadline = time.monotonic() + self.max_wait_seconds
        while True:
            body = await self.status(generation_id)
            status = body.get("status")
            if status == "COMPLETED":
                if not body.get("outputUrl"):
                    raise IntegrationError("Sync finished without an output file")
                return await self.fetch_bytes(body["outputUrl"])
            if status == "NO_OP":
                return None
            if status in FAILED:
                reason = body.get("error") or body.get("errorCode") or "no reason given"
                raise IntegrationError(f"Sync {status.lower()} the lip sync: {reason}")
            if time.monotonic() > deadline:
                raise IntegrationError("Sync timed out")
            await asyncio.sleep(self.poll_seconds)
