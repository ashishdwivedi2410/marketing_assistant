"""Motion agent: a slow push-in zoom plus each scene's on-screen text at the top."""

from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent
from core.tools import ENCODE, FPS, HEIGHT, WIDTH, build_ass, media_duration, run_ffmpeg

MAX_ZOOM = 1.08
ZOOM = (f"zoompan=z='min(zoom+0.0005,{MAX_ZOOM})':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":s={WIDTH}x{HEIGHT}:fps={FPS}")


def text_overlays(plan: dict[str, Any], video_seconds: float) -> list[tuple[float, float, str]]:
    """On-screen text per scene, with scene times stretched to the real video length."""
    total = plan.get("total_seconds") or 0
    stretch = video_seconds / total if total else 1.0
    return [(s["start"] * stretch, s["end"] * stretch, s["on_screen_text"])
            for s in plan.get("scenes", []) if s.get("on_screen_text")]


class MotionAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        source = ctx.state.get("captioned_cut")
        if not source:
            raise AgentError("no captioned cut")
        work = ctx.tools.workdir("motion")
        video = await ctx.tools.media_file(source, work, "captioned.mp4")
        duration = source.get("seconds") or await media_duration(video)

        filters = [ZOOM]
        overlays = text_overlays(ctx.state.get("scene_plan") or {}, duration)
        if overlays:
            font = (ctx.state.get("brand_profile") or {}).get("font", "Arial")
            ass = build_ass(overlays, font=font, size=72, alignment=8, margin_v=260, colour="&H0000E5FF")
            (work / "overlay.ass").write_text(ass, encoding="utf-8")
            filters.append("subtitles=overlay.ass")

        await run_ffmpeg(["-i", str(video), "-vf", ",".join(filters), *ENCODE, "-c:a", "copy", "motion.mp4"], cwd=work)
        asset = await ctx.tools.save_media("motion_cut.mp4", (work / "motion.mp4").read_bytes(), "video/mp4")
        return {"motion_cut": {**asset, "seconds": duration}, "_note": f"zoom + {len(overlays)} text overlays"}
