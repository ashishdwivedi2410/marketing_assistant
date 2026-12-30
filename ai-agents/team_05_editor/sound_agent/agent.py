"""Sound agent: background music that ducks under the voice, then loudness levelled for social platforms."""

from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent
from core.tools import ToolError, media_duration, run_ffmpeg

LOUDNESS = "loudnorm=I=-14:TP=-1.5:LRA=11"  # a common loudness target for social video
MUSIC_VOLUME = 0.3
DUCK_AND_MIX = (
    "[0:a]asplit=2[voice][key];"
    f"[1:a]volume={MUSIC_VOLUME}[bg];"
    "[bg][key]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[ducked];"
    f"[voice][ducked]amix=inputs=2:duration=first:dropout_transition=0,{LOUDNESS}[out]"
)
AUDIO_OUT = ["-c:a", "aac", "-b:a", "192k"]


class SoundAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        source = ctx.state.get("motion_cut") or ctx.state.get("captioned_cut")
        if not source:
            raise AgentError("no edited video to finish")
        work = ctx.tools.workdir("sound")
        video = await ctx.tools.media_file(source, work, "edit.mp4")
        music_url = ctx.state.get("music_url") or (ctx.state.get("brand_profile") or {}).get("music_url")

        note = "levelled loudness"
        if music_url:
            (work / "music").write_bytes(await ctx.tools.download(music_url))
            try:
                await run_ffmpeg(["-i", str(video), "-stream_loop", "-1", "-i", "music", "-filter_complex", DUCK_AND_MIX,
                                  "-map", "0:v", "-map", "[out]", "-c:v", "copy", *AUDIO_OUT, "-shortest", "final.mp4"], cwd=work)
                note = "music added under the voice, loudness levelled"
            except ToolError:
                music_url = None
                note = "music couldn't be mixed; levelled loudness only"
        if not music_url:
            await run_ffmpeg(["-i", str(video), "-af", LOUDNESS, "-c:v", "copy", *AUDIO_OUT, "final.mp4"], cwd=work)

        path = work / "final.mp4"
        seconds = await media_duration(path)
        asset = await ctx.tools.save_media("final_video.mp4", path.read_bytes(), "video/mp4")
        return {"final_video": {**asset, "seconds": round(seconds, 2)}, "_note": note}
