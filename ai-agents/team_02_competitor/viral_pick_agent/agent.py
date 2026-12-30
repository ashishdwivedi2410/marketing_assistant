"""Viral Pick agent: chooses which competitor hits are worth reacting to, and why they worked."""

from typing import Any

from core.base_agent import AgentContext, BaseAgent

MAX_PICKS = 3


class ViralPickAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        outliers = ctx.state.get("competitor_outliers") or []
        if not outliers:
            return {"viral_picks": [], "_note": "no competitor outliers to pick from"}

        compact = [{k: o.get(k) for k in ("id", "title", "account", "views", "likes", "comments", "duration",
                                          "ratio_to_median", "fast_starter", "url")} for o in outliers]
        topics = [t.get("topic") for t in (ctx.state.get("ranked_topics") or [])]
        data, _ = await self.ask_json(ctx, outliers=compact, topics=topics)
        known = {o["id"]: o for o in outliers}
        picks = []
        for pick in (data.get("picks", []) if isinstance(data, dict) else [])[:MAX_PICKS]:
            source = known.get(pick.get("id"))
            if source:  # only keep picks that point at a real post
                picks.append({**pick, "title": source.get("title"), "url": source.get("url"), "views": source.get("views"),
                              "duration": source.get("duration")})
        return {"viral_picks": picks, "_note": f"{len(picks)} picks"}
