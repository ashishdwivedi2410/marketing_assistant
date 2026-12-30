"""Lip Sync agent: makes sure the presenter's mouth matches the voiceover.

  - A HeyGen clip made from this exact voiceover already matches: passed through.
  - Otherwise (your own footage, or a HeyGen clip kept from before a fix),
    Sync re-matches the lips to the current voiceover.
Sync fetches both files by link, so it needs S3. If Sync isn't set up or fails,
the clip passes through unchanged and the note says why.
"""

from typing import Any

from core.base_agent import AgentContext, BaseAgent


class LipSyncAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        from app.integrations.base import IntegrationError

        avatar = ctx.state.get("avatar_clip")
        if not avatar:
            return {"synced_clip": None, "_note": "no avatar clip"}
        voice = ctx.state.get("voice_track") or {}
        if avatar.get("voice_sha1") and avatar["voice_sha1"] == voice.get("sha1"):
            return {"synced_clip": avatar, "_note": "lips already match (HeyGen used this voiceover)"}

        lipsync = ctx.tools.integration("media.lipsync")
        if not lipsync.is_configured():
            return {"synced_clip": avatar, "_note": "add SYNC_API_KEY to match the lips: passed the clip through"}
        video_url, audio_url = await ctx.tools.public_url(avatar), await ctx.tools.public_url(voice)
        if not (video_url and audio_url):
            return {"synced_clip": avatar, "_note": "Sync needs public file links (set up S3): passed the clip through"}

        try:
            data = await lipsync.sync(video_url=video_url, audio_url=audio_url)
        except IntegrationError as exc:
            return {"synced_clip": avatar, "_note": f"Sync failed, passed the clip through: {exc}"}
        if data is None:
            return {"synced_clip": avatar, "_note": "Sync found nothing to change: passed the clip through"}
        asset = await ctx.tools.save_media("synced.mp4", data, "video/mp4")
        return {"synced_clip": {**asset, "source": f"{avatar.get('source', 'avatar')}+sync", "voice_sha1": voice.get("sha1")},
                "_note": "lips matched to the voiceover with Sync"}
