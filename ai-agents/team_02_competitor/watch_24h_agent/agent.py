"""24h Watch agent: what competitors posted in the last 24 hours, and how fast it's growing.

Two sources:
  YouTube  views per hour for posts the Tracker found (plain numbers, no model)
  X        Grok reads the competitors' X posts from the last day with live X search.
           Uses the X handles in competitor_accounts["x"]; skipped when there are none.
If the X part fails (no XAI_API_KEY, for example), the YouTube numbers are still kept.
"""

from datetime import datetime, timedelta, timezone
from typing import Any

from core.base_agent import AgentContext, BaseAgent

WINDOW_HOURS = 24
MIN_HOURS = 0.25  # avoid huge numbers for posts a few minutes old
MAX_X_HANDLES = 20  # xAI's limit per search
MAX_X_POSTS = 30


def hours_since(published_at: str, now: datetime) -> float | None:
    try:
        published = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return max((now - published).total_seconds() / 3600, MIN_HOURS)


class Watch24hAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        velocity = youtube_velocity((ctx.state.get("competitor_posts") or {}).get("posts", []), now)
        handles = x_handles(ctx.state.get("competitor_accounts") or {})

        notes = [f"{len(velocity)} YouTube posts from the last 24h"]
        x_posts: dict[str, Any] = {"posts": [], "handles": handles}
        if handles:
            try:
                x_posts = await self.watch_x(ctx, handles, now)
                notes.append(f"{len(x_posts['posts'])} X posts")
            except Exception as exc:  # noqa: BLE001 - X is extra; keep the YouTube numbers
                x_posts["error"] = str(exc)
                notes.append(f"X skipped: {exc}")
        return {"competitor_velocity": velocity, "competitor_x_posts": x_posts, "_note": "; ".join(notes)}

    async def watch_x(self, ctx: AgentContext, handles: list[str], now: datetime) -> dict[str, Any]:
        # from_date includes that whole UTC day, so start yesterday to cover the last 24 hours.
        since = (now - timedelta(hours=WINDOW_HOURS)).date().isoformat()
        data, reply = await self.ask_json(
            ctx,
            search={"x": {"allowed_x_handles": handles, "from_date": since}},
            handles=", ".join(f"@{h}" for h in handles),
            since=since,
            niche=ctx.state.get("niche") or "not given",
        )
        posts = [clean_post(p) for p in (data.get("posts", []) if isinstance(data, dict) else [])]
        wanted = {h.lower() for h in handles}
        posts = [p for p in posts if p["account"].lower() in wanted and p["url"] and recent(p["posted_at"], now)][:MAX_X_POSTS]
        posts.sort(key=lambda p: p["views"] or p["likes"], reverse=True)
        return {
            "posts": posts,
            "summary": str(data.get("summary", "")) if isinstance(data, dict) else "",
            "handles": handles,
            "sources": reply.citations,
            "model": f"{reply.provider}/{reply.model}",
        }


def youtube_velocity(posts: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    velocity = []
    for post in posts:
        hours = hours_since(post.get("published_at", ""), now)
        if hours is None or hours > WINDOW_HOURS:
            continue
        velocity.append({
            "id": post["id"],
            "account": post.get("account"),
            "title": post.get("title"),
            "url": post.get("url"),
            "hours_since_publish": round(hours, 1),
            "views_per_hour": round(post.get("views", 0) / hours, 1),
        })
    velocity.sort(key=lambda v: v["views_per_hour"], reverse=True)
    return velocity


def recent(posted_at: Any, now: datetime) -> bool:
    """Keeps posts from the last 24 hours. Posts without a readable time are kept."""
    hours = hours_since(posted_at, now) if isinstance(posted_at, str) else None
    return hours is None or hours <= WINDOW_HOURS


def x_handles(accounts: dict[str, Any]) -> list[str]:
    raw = accounts.get("x") or accounts.get("twitter") or []
    handles = [str(h).strip().lstrip("@") for h in raw if str(h).strip().lstrip("@")]
    return list(dict.fromkeys(handles))[:MAX_X_HANDLES]


def clean_post(post: Any) -> dict[str, Any]:
    post = post if isinstance(post, dict) else {}
    return {
        "account": str(post.get("account", "")).strip().lstrip("@"),
        "text": str(post.get("text", "")).strip()[:500],
        "url": post.get("url") if str(post.get("url", "")).startswith("https://") else None,
        "posted_at": post.get("posted_at"),
        "views": _count(post.get("views")),
        "likes": _count(post.get("likes")),
        "reposts": _count(post.get("reposts")),
        "replies": _count(post.get("replies")),
        "why_it_works": str(post.get("why_it_works", "")).strip(),
    }


def _count(value: Any) -> int:
    try:
        return max(0, int(float(value)))
    except (TypeError, ValueError):
        return 0
