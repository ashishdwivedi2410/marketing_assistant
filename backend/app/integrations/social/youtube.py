"""YouTube: search what's working in a niche, upload videos, read video stats.

Uses the YouTube Data API v3. Setup: create OAuth credentials in Google Cloud,
enable "YouTube Data API v3", set GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET, and
GOOGLE_API_KEY for searches without a user login. See README.md for quota
and the audit Google requires before uploads can be public.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.integrations.base import IntegrationError, OAuthToken, PublishRequest, PublishResult, SocialPlatform
from app.integrations.google.oauth import GoogleOAuthMixin

API = "https://www.googleapis.com/youtube/v3"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"


class YouTube(GoogleOAuthMixin, SocialPlatform):
    name = "social.youtube"
    display_name = "YouTube"
    docs_url = "https://developers.google.com/youtube/v3"
    scopes = (
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube.readonly",
    )

    async def exchange_code(self, code: str, redirect_uri: str) -> OAuthToken:
        token = await super().exchange_code(code, redirect_uri)
        response = await self.http.get(f"{API}/channels", params={"part": "snippet", "mine": "true"}, headers=self.bearer(token))
        items = (await self.read_json(response)).get("items", [])
        if items:
            token.account_id = items[0]["id"]
            token.account_name = items[0]["snippet"].get("title")
        return token

    def _auth(self, token: OAuthToken | None) -> tuple[dict[str, str], dict[str, str]]:
        """(headers, params) using the user's login if given, else the API key."""
        if token:
            return self.bearer(token), {}
        if not self.settings.google_api_key:
            raise IntegrationError("YouTube search needs GOOGLE_API_KEY or a connected account")
        return {}, {"key": self.settings.google_api_key}

    async def search_videos(
        self,
        query: str,
        *,
        region: str | None = None,
        published_after: datetime | None = None,
        max_results: int = 25,
        token: OAuthToken | None = None,
    ) -> list[dict[str, Any]]:
        """Most-viewed recent videos for a query, with their stats. Reused for CACHE_TTL_HOURS."""
        key = [query, region, _day(published_after), max_results]
        return await self.cached("search", key, lambda: self._search_videos(
            query, region=region, published_after=published_after, max_results=max_results, token=token))

    async def _search_videos(self, query: str, *, region: str | None, published_after: datetime | None,
                             max_results: int, token: OAuthToken | None) -> list[dict[str, Any]]:
        headers, auth_params = self._auth(token)
        params: dict[str, Any] = {
            "part": "snippet",
            "q": query,
            "type": "video",
            "order": "viewCount",
            "maxResults": min(max_results, 50),
            **auth_params,
        }
        if region:
            params["regionCode"] = region
        if published_after:
            params["publishedAfter"] = published_after.isoformat().replace("+00:00", "Z")
        search = await self.read_json(await self.http.get(f"{API}/search", params=params, headers=headers))
        ids = [item["id"]["videoId"] for item in search.get("items", []) if item.get("id", {}).get("videoId")]
        return await self.video_details(ids, token=token)

    async def channel_videos(
        self,
        channel_id: str,
        *,
        published_after: datetime | None = None,
        max_results: int = 15,
        token: OAuthToken | None = None,
    ) -> list[dict[str, Any]]:
        """A channel's latest videos with stats (used by the competitor Tracker agent).

        Reused for at most an hour, because 24h Watch measures how fast the views grow.
        """
        key = [channel_id, _day(published_after), max_results]
        ttl = min(3600, self.settings.cache_ttl_hours * 3600)
        return await self.cached("channel", key, lambda: self._channel_videos(
            channel_id, published_after=published_after, max_results=max_results, token=token), ttl_seconds=ttl)

    async def _channel_videos(self, channel_id: str, *, published_after: datetime | None, max_results: int,
                              token: OAuthToken | None) -> list[dict[str, Any]]:
        headers, auth_params = self._auth(token)
        params: dict[str, Any] = {
            "part": "snippet",
            "channelId": channel_id,
            "type": "video",
            "order": "date",
            "maxResults": min(max_results, 50),
            **auth_params,
        }
        if published_after:
            params["publishedAfter"] = published_after.isoformat().replace("+00:00", "Z")
        search = await self.read_json(await self.http.get(f"{API}/search", params=params, headers=headers))
        ids = [item["id"]["videoId"] for item in search.get("items", []) if item.get("id", {}).get("videoId")]
        return await self.video_details(ids, token=token)

    async def video_details(self, video_ids: list[str], token: OAuthToken | None = None) -> list[dict[str, Any]]:
        if not video_ids:
            return []
        headers, auth_params = self._auth(token)
        params = {"part": "snippet,statistics,contentDetails", "id": ",".join(video_ids[:50]), **auth_params}
        data = await self.read_json(await self.http.get(f"{API}/videos", params=params, headers=headers))
        return [
            {
                "id": item["id"],
                "title": item["snippet"].get("title"),
                "channel": item["snippet"].get("channelTitle"),
                "published_at": item["snippet"].get("publishedAt"),
                "duration": item.get("contentDetails", {}).get("duration"),
                "views": int(item.get("statistics", {}).get("viewCount", 0)),
                "likes": int(item.get("statistics", {}).get("likeCount", 0)),
                "comments": int(item.get("statistics", {}).get("commentCount", 0)),
                "url": f"https://www.youtube.com/watch?v={item['id']}",
            }
            for item in data.get("items", [])
        ]

    async def publish(self, token: OAuthToken, request: PublishRequest) -> PublishResult:
        """Resumable upload: send metadata, get an upload URL, then send the video bytes."""
        video = await self.fetch_bytes(request.video_url)
        metadata = {
            "snippet": {
                "title": (request.title or request.caption)[:100],
                "description": request.caption[:5000],
                "tags": request.tags[:30],
                "categoryId": "22",  # People & Blogs; change per workspace later
            },
            "status": {"privacyStatus": request.privacy, "selfDeclaredMadeForKids": False},
        }
        start = await self.http.post(
            UPLOAD_URL,
            params={"uploadType": "resumable", "part": "snippet,status"},
            headers={
                **self.bearer(token),
                "X-Upload-Content-Type": "video/*",
                "X-Upload-Content-Length": str(len(video)),
            },
            json=metadata,
        )
        await self.read_json(start)
        upload_url = start.headers.get("Location")
        if not upload_url:
            raise IntegrationError("YouTube did not return an upload URL")
        uploaded = await self.read_json(
            await self.http.put(upload_url, content=video, headers={**self.bearer(token), "Content-Type": "video/*"})
        )
        video_id = uploaded["id"]
        return PublishResult(platform="youtube", post_id=video_id, url=f"https://www.youtube.com/watch?v={video_id}")

    async def metrics(self, token: OAuthToken, post_id: str) -> dict[str, Any]:
        details = await self.video_details([post_id], token=token)
        if not details:
            raise IntegrationError(f"YouTube video {post_id} not found")
        return {k: details[0][k] for k in ("views", "likes", "comments")}


def _day(value: datetime | None) -> str | None:
    """Dates in cache keys are rounded to the day, so "the last 14 days" matches all day long."""
    return value.strftime("%Y-%m-%d") if value else None
