"""Keywords agent: search keywords and hashtags for the rising topics."""

from typing import Any

from core.base_agent import AgentContext, BaseAgent


class KeywordsAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        search_queries: list[dict[str, Any]] = []
        site_url = ctx.state.get("site_url")
        if site_url:
            token = await ctx.tools.token("search_console")
            if token:
                search_queries = await ctx.tools.integration("google.search_console").top_queries(token, site_url, row_limit=25)

        trends = (ctx.state.get("trend_candidates") or {}).get("topics", [])
        data, reply = await self.ask_json(
            ctx,
            niche=ctx.state.get("niche"),
            trends=[t["topic"] for t in trends[:8]],
            search_queries=search_queries or "none (no website connected)",
        )
        topics = data.get("topics", []) if isinstance(data, dict) else []
        for item in topics:
            item["hashtags"] = [h if h.startswith("#") else f"#{h}" for h in item.get("hashtags", []) if h]
        return {
            "keywords": {"topics": topics, "site_queries": search_queries[:10], "sources": reply.citations},
            "_note": f"keywords for {len(topics)} topics",
        }
