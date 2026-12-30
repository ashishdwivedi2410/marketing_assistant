"""Tracker agent: pulls competitors' latest posts with their numbers.

Supported: YouTube (official API). Other platforms' official APIs don't share
other accounts' posts, so they're listed as unsupported instead of scraped.
"""

from datetime import datetime, timedelta, timezone
from typing import Any

from core.base_agent import AgentContext, BaseAgent

LOOKBACK_DAYS = 30
MAX_CHANNELS = 10


class TrackerAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        from app.integrations.base import IntegrationError

        accounts = ctx.state.get("competitor_accounts") or {}
        if not accounts:
            return {"competitor_posts": {"posts": [], "unsupported_platforms": []}, "_note": "no competitors set"}

        youtube = ctx.tools.integration("social.youtube")
        token = await ctx.tools.token("youtube")
        since = datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS)
        posts: list[dict[str, Any]] = []
        errors: dict[str, str] = {}
        for channel in (accounts.get("youtube") or [])[:MAX_CHANNELS]:
            try:
                videos = await youtube.channel_videos(channel, published_after=since, max_results=15, token=token)
            except IntegrationError as exc:
                errors[channel] = str(exc)
                continue
            posts += [{**v, "platform": "youtube", "account": channel} for v in videos]

        unsupported = sorted(p for p in accounts if p != "youtube")
        return {
            "competitor_posts": {"posts": posts, "unsupported_platforms": unsupported, "errors": errors},
            "_note": f"{len(posts)} competitor posts",
        }
