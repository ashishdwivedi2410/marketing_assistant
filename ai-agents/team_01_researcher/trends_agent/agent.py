"""Trends agent: finds topics rising right now in the niche, with sources.

Default model: Grok, which searches X posts and the web while it answers
(Perplexity is the backup and searches the web).
"""

from typing import Any

from core.base_agent import AgentContext, BaseAgent


class TrendsAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        data, reply = await self.ask_json(
            ctx,
            niche=ctx.state.get("niche"),
            region=ctx.state.get("region") or "worldwide",
            topic=ctx.state.get("topic") or "none (pick freely)",
        )
        topics = data.get("topics", []) if isinstance(data, dict) else data
        clean = [
            {
                "topic": str(t.get("topic", "")).strip(),
                "why": t.get("why", ""),
                "trend_score": _score(t.get("trend_score")),
                "sources": [s for s in t.get("sources", []) if isinstance(s, str)],
            }
            for t in topics
            if isinstance(t, dict) and t.get("topic")
        ]
        clean.sort(key=lambda t: t["trend_score"], reverse=True)
        return {
            "trend_candidates": {"topics": clean[:10], "sources": reply.citations, "model": f"{reply.provider}/{reply.model}"},
            "_note": f"{len(clean)} rising topics",
        }


def _score(value: Any) -> float:
    try:
        return max(0.0, min(10.0, float(value)))
    except (TypeError, ValueError):
        return 5.0
