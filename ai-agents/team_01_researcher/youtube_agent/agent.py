"""YouTube agent: what's getting views in the niche right now, and why."""

from datetime import datetime, timedelta, timezone
from typing import Any

from core.base_agent import AgentContext, BaseAgent

LOOKBACK_DAYS = 14


class YouTubeAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        from app.integrations.base import IntegrationError

        youtube = ctx.tools.integration("social.youtube")
        token = await ctx.tools.token("youtube")
        region = ctx.state.get("region")
        niche = ctx.state.get("niche") or ""
        try:
            videos = await youtube.search_videos(
                niche,
                region=region if isinstance(region, str) and len(region) == 2 else None,
                published_after=datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS),
                max_results=20,
                token=token,
            )
        except IntegrationError as exc:
            return {"youtube_insights": {"skipped": str(exc)}, "_note": "skipped: no YouTube access"}

        if not videos:
            return {"youtube_insights": {"top_videos": [], "patterns": []}, "_note": "no recent videos found"}

        compact = [{k: v[k] for k in ("title", "channel", "views", "likes", "duration", "published_at")} for v in videos]
        data, _ = await self.ask_json(ctx, niche=niche, videos=compact)
        insights = data if isinstance(data, dict) else {}
        insights["top_videos"] = videos[:10]  # keep the real numbers, not the model's copy
        return {"youtube_insights": insights, "_note": f"analysed {len(videos)} videos"}
