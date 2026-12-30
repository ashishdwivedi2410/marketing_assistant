"""Scenes agent: splits the script into timed scenes with a shot type and footage idea for each."""

from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent

WORDS_PER_SECOND = 2.5
MIN_SCENE_SECONDS = 1.5
SHOTS = ("avatar", "broll", "text")


def time_scenes(raw: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], float]:
    """Gives each scene an id, a valid shot type, and start/end times from its word count."""
    scenes, clock = [], 0.0
    for i, scene in enumerate(raw, start=1):
        voiceover = str(scene.get("voiceover", "")).strip()
        if not voiceover:
            continue
        seconds = max(MIN_SCENE_SECONDS, len(voiceover.split()) / WORDS_PER_SECOND)
        shot = scene.get("shot") if scene.get("shot") in SHOTS else "broll"
        scenes.append({
            "id": f"s{i}",
            "voiceover": voiceover,
            "shot": shot,
            "broll_query": scene.get("broll_query") or voiceover[:60],
            "on_screen_text": (scene.get("on_screen_text") or "").strip()[:60],
            "start": round(clock, 2),
            "end": round(clock + seconds, 2),
        })
        clock += seconds
    return scenes, round(clock, 2)


class ScenesAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        final = ctx.state.get("script_final") or {}
        fmt = ctx.state.get("winning_formats") or {}
        data, _ = await self.ask_json(
            ctx,
            hook=final.get("hook", ""),
            script=final.get("script", ""),
            visual_style=fmt.get("visual_style", "fast cuts with B-roll"),
            fix=self.fix_instructions(ctx) or "none",
        )
        scenes, total = time_scenes(data.get("scenes", []) if isinstance(data, dict) else [])
        if not scenes:
            raise AgentError("the model returned no scenes")
        return {
            "scene_plan": {"scenes": scenes, "total_seconds": total, "words_per_second": WORDS_PER_SECOND},
            "_note": f"{len(scenes)} scenes, about {total:.0f}s",
        }
