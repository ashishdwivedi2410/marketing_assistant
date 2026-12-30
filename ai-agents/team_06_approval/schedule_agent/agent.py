"""Schedule agent: picks when to post on each platform.

Uses the hour that got the most views in the brand's own past posts (once
there are at least MIN_POSTS on that platform). Until then it uses starting
defaults, which you should tune to your audience. Set brand_profile
"post_immediately": true to post as soon as the post is approved.
"""

from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from core.base_agent import AgentContext, BaseAgent

DEFAULT_HOURS = {"youtube": 18, "instagram": 19, "tiktok": 20, "facebook": 13, "linkedin": 9, "x": 12, "pinterest": 20}
MIN_LEAD = timedelta(minutes=30)
MIN_POSTS = 3


def best_hours(history: list[dict[str, Any]], tz: ZoneInfo) -> dict[str, int]:
    """Per platform, the local hour whose posts averaged the most views."""
    views: dict[str, dict[int, list[float]]] = {}
    for row in history:
        posted_at = row.get("posted_at")
        if not posted_at:
            continue
        hour = datetime.fromtimestamp(posted_at, tz).hour
        views.setdefault(row["platform"], {}).setdefault(hour, []).append(float((row.get("metrics") or {}).get("views") or 0))
    best = {}
    for platform, by_hour in views.items():
        if sum(len(v) for v in by_hour.values()) >= MIN_POSTS:
            best[platform] = max(by_hour, key=lambda h: sum(by_hour[h]) / len(by_hour[h]))
    return best


def next_slot(now: datetime, hour: int) -> datetime:
    slot = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    return slot if slot >= now + MIN_LEAD else slot + timedelta(days=1)


class ScheduleAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        try:
            tz = ZoneInfo(ctx.state.get("timezone") or "UTC")
        except ZoneInfoNotFoundError:
            tz = ZoneInfo("UTC")
        now = datetime.now(tz)
        immediately = bool((ctx.state.get("brand_profile") or {}).get("post_immediately"))
        learned = best_hours(ctx.state.get("performance_history") or [], tz)

        schedule = {}
        for platform in ctx.state.get("platforms") or []:
            if immediately:
                slot, basis = now, "post as soon as approved"
            elif platform in learned:
                slot, basis = next_slot(now, learned[platform]), "your best hour so far"
            else:
                slot, basis = next_slot(now, DEFAULT_HOURS.get(platform, 18)), "starting default"
            schedule[platform] = {"at": slot.isoformat(timespec="minutes"), "unix": slot.timestamp(), "basis": basis}
        return {"schedule": schedule, "_note": ", ".join(f"{p} {s['at'][11:16]}" for p, s in schedule.items())}
