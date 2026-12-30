"""Views agent: finds competitor posts doing far better than that account usually does."""

from statistics import median
from typing import Any

from core.base_agent import AgentContext, BaseAgent

OUTLIER_RATIO = 2.0  # at least 2x the account's median views
FAST_STARTERS = 3  # also keep the 3 fastest posts from the last 24h
MAX_OUTLIERS = 10


class ViewsAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        posts = (ctx.state.get("competitor_posts") or {}).get("posts", [])
        velocity = ctx.state.get("competitor_velocity") or []

        by_account: dict[str, list[int]] = {}
        for post in posts:
            by_account.setdefault(post.get("account", ""), []).append(post.get("views", 0))
        medians = {account: median(views) for account, views in by_account.items() if views}

        fast_ids = {v["id"] for v in velocity[:FAST_STARTERS]}
        outliers = []
        for post in posts:
            typical = medians.get(post.get("account", ""), 0)
            ratio = post.get("views", 0) / typical if typical else 0
            if ratio >= OUTLIER_RATIO or post["id"] in fast_ids:
                outliers.append({**post, "ratio_to_median": round(ratio, 2), "fast_starter": post["id"] in fast_ids})
        outliers.sort(key=lambda p: (p["fast_starter"], p["ratio_to_median"]), reverse=True)
        return {"competitor_outliers": outliers[:MAX_OUTLIERS], "_note": f"{len(outliers)} outliers"}
