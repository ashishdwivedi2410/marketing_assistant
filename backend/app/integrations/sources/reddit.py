"""Reddit: hot and rising posts, and searches, inside niche subreddits.

Uses app-only OAuth (no user login). Set REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET
and a descriptive REDDIT_USER_AGENT. Follow Reddit's API terms and rate limits.
"""

from __future__ import annotations

import time
from typing import Any, Literal

from app.integrations.base import Integration

TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
API = "https://oauth.reddit.com"
Sort = Literal["hot", "new", "rising", "top"]


class Reddit(Integration):
    name = "sources.reddit"
    display_name = "Reddit"
    auth = "app"
    required_settings = ("reddit_client_id", "reddit_client_secret")
    docs_url = "https://www.reddit.com/dev/api"

    _token: str | None = None
    _token_expires: float = 0

    async def _headers(self) -> dict[str, str]:
        self.require_configured()
        if not self._token or time.time() > self._token_expires - 60:
            data = await self.read_json(
                await self.http.post(
                    TOKEN_URL,
                    data={"grant_type": "client_credentials"},
                    auth=(self.settings.reddit_client_id, self.settings.reddit_client_secret),
                    headers={"User-Agent": self.settings.reddit_user_agent},
                )
            )
            self._token = data["access_token"]
            self._token_expires = time.time() + int(data.get("expires_in", 3600))
        return {"Authorization": f"Bearer {self._token}", "User-Agent": self.settings.reddit_user_agent}

    async def posts(
        self, subreddit: str, *, sort: Sort = "hot", limit: int = 25, time_filter: str = "day"
    ) -> list[dict[str, Any]]:
        """A subreddit's posts. Reused for CACHE_TTL_HOURS."""
        params: dict[str, Any] = {"limit": min(limit, 100)}
        if sort == "top":
            params["t"] = time_filter

        async def fetch() -> list[dict[str, Any]]:
            data = await self.read_json(await self.http.get(f"{API}/r/{subreddit}/{sort}", params=params, headers=await self._headers()))
            return [_post(child["data"]) for child in data.get("data", {}).get("children", [])]

        return await self.cached("posts", [subreddit, sort, params], fetch)

    async def search(
        self, subreddit: str, query: str, *, sort: str = "relevance", limit: int = 25, time_filter: str = "month"
    ) -> list[dict[str, Any]]:
        """Search inside a subreddit. Reused for CACHE_TTL_HOURS."""
        params = {"q": query, "restrict_sr": 1, "sort": sort, "t": time_filter, "limit": min(limit, 100)}

        async def fetch() -> list[dict[str, Any]]:
            data = await self.read_json(await self.http.get(f"{API}/r/{subreddit}/search", params=params, headers=await self._headers()))
            return [_post(child["data"]) for child in data.get("data", {}).get("children", [])]

        return await self.cached("search", [subreddit, params], fetch)


def _post(p: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": p.get("id"),
        "title": p.get("title"),
        "text": (p.get("selftext") or "")[:1000],
        "score": p.get("score", 0),
        "comments": p.get("num_comments", 0),
        "created_utc": p.get("created_utc"),
        "url": f"https://www.reddit.com{p.get('permalink', '')}",
    }
