"""AI avatar (talking-head) video with HeyGen.

HeyGen renders a presenter who speaks our own voiceover. We send the audio
(a public link, or the file itself when S3 isn't set up) and an avatar ID.
HeyGen drives the lips from that audio, so the clip needs no separate lip sync.

Env: HEYGEN_API_KEY, HEYGEN_AVATAR_ID (the default presenter; a brand profile's
avatar_id wins), HEYGEN_ENGINE (blank = HeyGen's default; or avatar_iv,
heygen-avatar-6, heygen-avatar-6-turbo), HEYGEN_RESOLUTION (720p, 1080p, 4k).
Find avatar IDs in your HeyGen account. Used by the AI Avatar agent.
"""

from __future__ import annotations

from typing import Any

from app.integrations.base import Integration, IntegrationError

API = "https://api.heygen.com/v3"
STATUS = {"pending": "pending", "processing": "running", "completed": "succeeded", "failed": "failed"}


class Avatar(Integration):
    name = "media.avatar"
    display_name = "AI avatar (HeyGen)"
    auth = "app"
    required_settings = ("heygen_api_key",)
    docs_url = "https://developers.heygen.com/docs/audio-to-video"

    @property
    def default_avatar_id(self) -> str:
        return self.settings.heygen_avatar_id

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.settings.heygen_api_key}

    async def upload_audio(self, data: bytes, *, filename: str, content_type: str) -> str:
        """Uploads the voiceover to HeyGen (for when it has no public link). Returns an asset id."""
        self.require_configured()
        response = await self.http.post(f"{API}/assets", headers=self._headers(),
                                        files={"file": (filename, data, content_type)})
        asset_id = _data(await self.read_json(response)).get("asset_id")
        if not asset_id:
            raise IntegrationError("HeyGen didn't return an asset id for the voiceover")
        return asset_id

    async def create_video(self, *, avatar_id: str, audio_url: str | None = None,
                           audio_asset_id: str | None = None, title: str = "") -> str:
        """Starts a 9:16 presenter video speaking the given audio. Returns HeyGen's video id."""
        self.require_configured()
        if bool(audio_url) == bool(audio_asset_id):
            raise IntegrationError("Give HeyGen exactly one of audio_url or audio_asset_id")
        body: dict[str, Any] = {
            "type": "avatar",
            "avatar_id": avatar_id,
            "aspect_ratio": "9:16",
            "resolution": self.settings.heygen_resolution,
            "fit": "cover",
        }
        if audio_url:
            body["audio_url"] = audio_url
        else:
            body["audio_asset_id"] = audio_asset_id
        if title:
            body["title"] = title[:200]
        if self.settings.heygen_engine:
            body["engine"] = {"type": self.settings.heygen_engine}

        response = await self.http.post(f"{API}/videos", headers=self._headers(), json=body)
        video_id = _data(await self.read_json(response)).get("video_id")
        if not video_id:
            raise IntegrationError("HeyGen didn't return a video id")
        return video_id

    async def status(self, video_id: str) -> dict[str, Any]:
        """{"status": "pending|running|succeeded|failed", "video_url": ..., "error": ...}"""
        self.require_configured()
        response = await self.http.get(f"{API}/videos/{video_id}", headers=self._headers())
        video = _data(await self.read_json(response))
        return {
            "status": STATUS.get(video.get("status"), "running"),
            "video_url": video.get("video_url"),
            "error": video.get("failure_message") or video.get("failure_code"),
            "seconds": video.get("duration"),
        }


def _data(body: Any) -> dict[str, Any]:
    """HeyGen wraps results in {"data": {...}}."""
    if isinstance(body, dict):
        return body.get("data") if isinstance(body.get("data"), dict) else body
    return {}
