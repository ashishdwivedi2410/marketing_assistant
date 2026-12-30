"""Voice agent: records the voiceover for the final script (through the backend).

ElevenLabs first; OpenAI is the backup voice when ElevenLabs isn't set up or fails.
The track gets a fingerprint (sha1) so the Lip Sync agent can tell whether a
presenter clip was made from this exact recording.
"""

import hashlib
from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent
from core.tools import media_duration


class VoiceAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        text = (ctx.state.get("script_final") or {}).get("full_text", "").strip()
        if not text:
            raise AgentError("no final script to read")
        profile = ctx.state.get("brand_profile") or {}
        voice = ctx.tools.integration("media.voice")
        if hasattr(voice, "speak"):
            speech = await voice.speak(text, voice_id=profile.get("voice_id"))
            audio, content_type, extension, provider = speech.audio, speech.content_type, speech.extension, speech.provider
        else:  # an older voice integration with ElevenLabs only
            audio, content_type, extension, provider = await voice.synthesize(text, voice_id=profile.get("voice_id")), "audio/mpeg", "mp3", "elevenlabs"

        name = f"voice.{extension}"
        asset = await ctx.tools.save_media(name, audio, content_type)
        path = await ctx.tools.media_file(asset, ctx.tools.workdir("voice"), name)
        seconds = await media_duration(path)
        track = {**asset, "seconds": round(seconds, 2), "provider": provider, "sha1": hashlib.sha1(audio).hexdigest()}
        return {"voice_track": track, "_note": f"{seconds:.1f}s voiceover ({provider})"}
