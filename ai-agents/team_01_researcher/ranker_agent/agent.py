"""Ranker agent: scores every candidate topic and picks what to make."""

from typing import Any

from core.base_agent import AgentContext, BaseAgent


class RankerAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        state = ctx.state
        user_topic = state.get("topic")
        history = state.get("performance_history") or []
        data, _ = await self.ask_json(
            ctx,
            niche=state.get("niche"),
            topic=user_topic or "none (pick the best)",
            trends=(state.get("trend_candidates") or {}).get("topics", []),
            reddit=_without(state.get("reddit_insights"), "hot_threads"),
            youtube=_without(state.get("youtube_insights"), "top_videos"),
            keywords=(state.get("keywords") or {}).get("topics", []),
            history=history[-20:] or "no posts yet",
        )
        ranked = [r for r in (data.get("ranked", []) if isinstance(data, dict) else []) if isinstance(r, dict) and r.get("topic")]
        ranked.sort(key=lambda r: float(r.get("score", 0) or 0), reverse=True)

        # The user's own topic always comes first; research only shapes its angle.
        if user_topic and (not ranked or ranked[0]["topic"].strip().lower() != user_topic.strip().lower()):
            match = next((r for r in ranked if user_topic.lower() in r["topic"].lower()), None)
            first = match or {"topic": user_topic, "score": 10, "reason": "chosen by the user", "angle": ""}
            ranked = [first] + [r for r in ranked if r is not first]

        if not ranked:
            raise ValueError("no topics to rank: give the job a topic or connect research sources")
        return {"ranked_topics": ranked[:5], "_note": f"top pick: {ranked[0]['topic']}"}


def _without(value: Any, key: str) -> Any:
    return {k: v for k, v in value.items() if k != key} if isinstance(value, dict) else value
