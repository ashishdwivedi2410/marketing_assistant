"""Reddit agent: what people in the niche are asking and complaining about."""

from typing import Any

from core.base_agent import AgentContext, BaseAgent

MAX_SUBREDDITS = 5


class RedditAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        reddit = ctx.tools.integration("sources.reddit")
        if not reddit.is_configured():
            return {"reddit_insights": {"skipped": "Reddit keys not set"}, "_note": "skipped: no Reddit keys"}

        niche = ctx.state.get("niche") or ""
        subreddits = ctx.state.get("subreddits") or ["all"]
        posts: dict[str, dict[str, Any]] = {}
        for sub in subreddits[:MAX_SUBREDDITS]:
            found = await reddit.search(sub, niche, sort="top", time_filter="week", limit=15)
            if sub != "all":
                found += await reddit.posts(sub, sort="hot", limit=15)
            for post in found:
                posts[post["id"]] = post

        top = sorted(posts.values(), key=lambda p: p["score"], reverse=True)[:30]
        if not top:
            return {"reddit_insights": {"questions": [], "pain_points": [], "hot_threads": []}, "_note": "no posts found"}

        compact = [{"title": p["title"], "text": p["text"][:300], "score": p["score"], "comments": p["comments"]} for p in top]
        data, _ = await self.ask_json(ctx, niche=niche, posts=compact)
        insights = data if isinstance(data, dict) else {}
        insights["hot_threads"] = [{"title": p["title"], "url": p["url"], "score": p["score"]} for p in top[:5]]
        return {"reddit_insights": insights, "_note": f"read {len(top)} posts"}
