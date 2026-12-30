"""Scorer agent: scores the script and hooks, picks the best hook, and sends weak drafts back to the Writer."""

from typing import Any

from core.base_agent import AgentContext, BaseAgent

PASS_SCORE = 7.0  # out of 10


class ScorerAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        script = ctx.state.get("script_draft") or {}
        hooks = ctx.state.get("hook_options") or []
        history = ctx.state.get("performance_history") or []
        data, _ = await self.ask_json(
            ctx,
            script=script.get("script", ""),
            hooks=[{"index": i, **h} for i, h in enumerate(hooks)],
            style_guide=ctx.state.get("style_guide") or "none",
            history=history[-10:] or "no past posts yet",
            pass_score=PASS_SCORE,
        )
        data = data if isinstance(data, dict) else {}
        try:
            score = float(data.get("score", 0))
        except (TypeError, ValueError):
            score = 0.0
        index = data.get("best_hook_index", 0)
        if not isinstance(index, int) or not 0 <= index < len(hooks):
            index = 0
        passed = score >= PASS_SCORE
        return {
            "script_score": {"score": score, "passed": passed, "feedback": data.get("feedback", []),
                             "hook_scores": data.get("hook_scores", [])},
            "chosen_hook": hooks[index]["hook"] if hooks else "",
            "_loop_back": not passed,
            "_note": f"score {score:g}/10" + ("" if passed else " - sent back to the Writer"),
        }
