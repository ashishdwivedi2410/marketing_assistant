"""Fact Check agent: checks every claim against live sources and fixes what isn't supported."""

from typing import Any

from core.base_agent import AgentContext, BaseAgent


class FactCheckAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        draft = ctx.state.get("script_draft") or {}
        hook = ctx.state.get("chosen_hook") or ""
        data, reply = await self.ask_json(ctx, hook=hook, script=draft.get("script", ""))
        data = data if isinstance(data, dict) else {}
        claims = [c for c in data.get("claims", []) if isinstance(c, dict)]
        script = (data.get("revised_script") or draft.get("script", "")).strip()
        flagged = [c for c in claims if c.get("verdict") != "supported"]
        return {
            "fact_check_report": {"claims": claims, "changed": script != draft.get("script", "").strip(),
                                  "sources": reply.citations},
            "script_final": {
                "title": draft.get("title", ""),
                "hook": hook,
                "script": script,
                "full_text": f"{hook} {script}".strip(),
            },
            "_note": f"{len(claims)} claims checked, {len(flagged)} fixed or flagged",
        }
