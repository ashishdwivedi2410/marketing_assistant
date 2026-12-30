"""Analytics agent: schedules metric pulls for new posts and turns past results into lessons.

The lessons feed back into research: the Ranker and Scorer read performance_history.
"""

import time
from datetime import datetime, timezone
from typing import Any

from core.base_agent import AgentContext, BaseAgent

PULL_AFTER = {"1h": 3600, "24h": 86400, "7d": 7 * 86400}
MIN_HISTORY = 3  # posts with metrics before asking the model for lessons


class AnalyticsAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        new_posts = ctx.control.get("new_posts") or []
        enqueue, pulls = [], {}
        if new_posts:
            base = time.time()
            for label, delay in PULL_AFTER.items():
                enqueue.append({"name": "pull_post_metrics", "at": base + delay, "kwargs": {"job_id": ctx.job["id"]}})
                pulls[label] = datetime.fromtimestamp(base + delay, tz=timezone.utc).isoformat(timespec="minutes")

        history = ctx.state.get("performance_history") or []
        insights = None
        if len(history) >= MIN_HISTORY:
            compact = [{"platform": h.get("platform"), "metrics": h.get("metrics"), "posted_at": h.get("posted_at")}
                       for h in history[-40:]]
            insights, _ = await self.ask_json(ctx, history=compact)

        return {
            "performance": {"insights": insights, "metric_pulls": pulls, "posts": list((ctx.state.get("post_ids") or {}))},
            "_enqueue": enqueue,
            "_note": (f"metrics scheduled for {', '.join(new_posts)}" if new_posts else "no new posts")
                     + ("; lessons updated" if insights else ""),
        }
