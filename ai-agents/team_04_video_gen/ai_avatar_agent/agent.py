"""AI Avatar agent: a presenter clip that speaks the voiceover.

Three ways to get one, tried in this order:
  1. Your own footage: brand_profile.presenter_video_url (a public link to a
     clip of you talking to camera). The Lip Sync agent then matches the lips
     to the voiceover with Sync.
  2. Reuse: on a fix, when the voiceover changed but the last HeyGen clip is
     still there, keep that clip and let Lip Sync re-match the lips. Much
     cheaper than a new HeyGen render.
  3. HeyGen: renders a presenter (brand_profile.avatar_id, or HEYGEN_AVATAR_ID)
     speaking the voiceover. HeyGen drives the lips from our audio, so Lip Sync
     passes this clip through.
1 and 2 need SYNC_API_KEY and S3 (Sync fetches the files by link). With none of
these, it returns no clip and every scene uses B-roll.
"""

import asyncio
from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent

NO_CLIP = "all scenes use B-roll"


class AIAvatarAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        profile = ctx.state.get("brand_profile") or {}
        voice = ctx.state.get("voice_track") or {}
        lipsync = ctx.tools.integration("media.lipsync")
        can_resync = lipsync.is_configured() and bool(await ctx.tools.public_url(voice))

        presenter = profile.get("presenter_video_url")
        if presenter and can_resync:
            clip = {"url": presenter, "content_type": "video/mp4", "source": "presenter", "voice_sha1": None}
            return {"avatar_clip": clip, "_note": "using your presenter footage; Lip Sync matches the lips"}

        previous = ctx.state.get("avatar_clip") or {}
        if previous.get("source") == "heygen" and previous.get("voice_sha1") != voice.get("sha1") and can_resync:
            return {"avatar_clip": previous, "_note": "kept the last HeyGen clip; Lip Sync matches it to the new voiceover"}

        avatar = ctx.tools.integration("media.avatar")
        if not avatar.is_configured():
            why = ("your presenter footage needs SYNC_API_KEY and S3" if presenter
                   else "add HEYGEN_API_KEY for an AI presenter")
            return {"avatar_clip": None, "_note": f"{why}: {NO_CLIP}"}
        avatar_id = profile.get("avatar_id") or getattr(avatar, "default_avatar_id", "")
        if not avatar_id:
            return {"avatar_clip": None, "_note": f"set HEYGEN_AVATAR_ID (or avatar_id in the brand profile): {NO_CLIP}"}

        title = f"marketing-driver: {ctx.job.get('topic') or ctx.job.get('id', '')}"
        audio_url = await ctx.tools.public_url(voice)
        if audio_url:
            job_id = await avatar.create_video(avatar_id=avatar_id, audio_url=audio_url, title=title)
        else:  # no S3: send HeyGen the file itself
            content_type = voice.get("content_type") or "audio/mpeg"
            extension = "wav" if "wav" in content_type else "mp3"
            asset_id = await avatar.upload_audio(await ctx.tools.read_media(voice), filename=f"voice.{extension}",
                                                 content_type=content_type)
            job_id = await avatar.create_video(avatar_id=avatar_id, audio_asset_id=asset_id, title=title)

        interval = ctx.settings.get("poll_seconds", 10)
        for _ in range(ctx.settings.get("max_polls", 90)):
            status = await avatar.status(job_id)
            if status["status"] == "succeeded":
                asset = await ctx.tools.save_media("avatar.mp4", await ctx.tools.download(status["video_url"]), "video/mp4")
                clip = {**asset, "source": "heygen", "voice_sha1": voice.get("sha1"), "heygen_video_id": job_id}
                return {"avatar_clip": clip, "_note": "HeyGen presenter ready"}
            if status["status"] == "failed":
                raise AgentError(f"HeyGen video failed: {status.get('error') or 'no reason given'}")
            await asyncio.sleep(interval)
        raise AgentError("HeyGen video timed out")
