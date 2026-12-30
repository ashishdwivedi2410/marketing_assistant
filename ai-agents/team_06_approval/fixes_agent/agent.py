"""Fixes agent: turns the reviewer's notes into a plan: which agents to re-run, and what each should change.

The orchestrator then re-runs those agents and everything that depends on them.
"""

from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent

# Agents a review can send work back to, and what each one controls.
FIXABLE = {
    "writer_agent": "the script, title, caption and hashtags",
    "hooks_agent": "the opening line",
    "fact_check_agent": "claims and facts in the script",
    "scenes_agent": "the shot list: which visuals go where, on-screen text",
    "voice_agent": "the voiceover recording",
    "broll_agent": "the footage in B-roll scenes",
    "cuts_agent": "the edit and pacing",
    "captions_agent": "the burned-in captions (style or text)",
    "motion_agent": "zooms and on-screen text animation",
    "sound_agent": "background music and volume",
    "cover_agent": "the cover / thumbnail image",
}


class FixesAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        notes = (ctx.state.get("reviewer_notes") or "").strip()
        if not notes:
            raise AgentError("changes were requested without notes")
        final = ctx.state.get("script_final") or {}
        data, _ = await self.ask_json(
            ctx,
            notes=notes,
            title=final.get("title", ""),
            script=final.get("full_text", ""),
            caption=ctx.state.get("post_caption", ""),
            agents=FIXABLE,
        )
        data = data if isinstance(data, dict) else {}
        rerun = [a for a in data.get("rerun", []) if a in FIXABLE] or ["writer_agent"]  # safe default: rewrite
        instructions = {a: str(text) for a, text in (data.get("instructions") or {}).items() if a in rerun}
        for agent in rerun:
            instructions.setdefault(agent, notes)
        return {
            "fix_plan": {"rerun": rerun, "instructions": instructions, "summary": data.get("summary", ""), "notes": notes},
            "_note": f"re-running {', '.join(rerun)}",
        }
