"""Cuts agent: assembles the scenes into one vertical video over the voiceover.

Each scene becomes a 1080x1920 segment, timed to the real voiceover length:
avatar scenes are cut from the avatar clip, B-roll scenes loop their clip,
text scenes get a plain brand-colour card (the Motion agent adds the words).
"""

from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent
from core.tools import ENCODE, FIT_VERTICAL, FPS, HEIGHT, WIDTH, media_duration, run_ffmpeg

MIN_SEGMENT = 0.5


class CutsAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        plan = ctx.state.get("scene_plan") or {}
        voice = ctx.state.get("voice_track")
        clips = ctx.state.get("broll_clips") or {}
        avatar = ctx.state.get("synced_clip")
        if not plan.get("scenes") or not voice:
            raise AgentError("needs a scene plan and a voice track")

        work = ctx.tools.workdir("cuts")
        voice_path = await ctx.tools.media_file(voice, work, ctx.tools.audio_name(voice))
        voice_seconds = voice.get("seconds") or await media_duration(voice_path)
        stretch = voice_seconds / plan["total_seconds"] if plan.get("total_seconds") else 1.0
        avatar_path = await ctx.tools.media_file(avatar, work, "avatar.mp4") if avatar else None
        colour = (ctx.state.get("brand_profile") or {}).get("color", "#111111")

        names = []
        for i, scene in enumerate(plan["scenes"]):
            start = scene["start"] * stretch
            length = f"{max(MIN_SEGMENT, (scene['end'] - scene['start']) * stretch):.3f}"
            if scene["shot"] == "avatar" and avatar_path:
                source = ["-ss", f"{start:.3f}", "-t", length, "-i", str(avatar_path)]
            elif clips.get(scene["id"]):
                clip = await ctx.tools.media_file(clips[scene["id"]], work, f"clip_{i:02d}.mp4")
                source = ["-stream_loop", "-1", "-t", length, "-i", str(clip)]
            else:
                source = ["-f", "lavfi", "-t", length, "-i", f"color=c={colour}:s={WIDTH}x{HEIGHT}:r={FPS}"]
            name = f"seg_{i:02d}.mp4"
            await run_ffmpeg([*source, "-vf", FIT_VERTICAL, "-an", *ENCODE, name], cwd=work)
            names.append(name)

        (work / "list.txt").write_text("".join(f"file '{n}'\n" for n in names))
        await run_ffmpeg(
            ["-f", "concat", "-safe", "0", "-i", "list.txt", "-i", str(voice_path), "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "rough_cut.mp4"],
            cwd=work,
        )
        asset = await ctx.tools.save_media("rough_cut.mp4", (work / "rough_cut.mp4").read_bytes(), "video/mp4")
        return {"rough_cut": {**asset, "seconds": round(voice_seconds, 2)}, "_note": f"{len(names)} segments, {voice_seconds:.1f}s"}
