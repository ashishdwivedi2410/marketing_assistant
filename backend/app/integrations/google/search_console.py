"""Google Search Console: the search queries that bring people to the user's website.

Used by the Keywords agent. Same Google login as YouTube (separate consent).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any
from urllib.parse import quote

from app.integrations.base import Integration, OAuthToken
from app.integrations.google.oauth import GoogleOAuthMixin

API = "https://www.googleapis.com/webmasters/v3"


class SearchConsole(GoogleOAuthMixin, Integration):
    name = "google.search_console"
    display_name = "Google Search Console"
    auth = "oauth2"
    scopes = ("https://www.googleapis.com/auth/webmasters.readonly",)
    docs_url = "https://developers.google.com/webmaster-tools"

    async def sites(self, token: OAuthToken) -> list[str]:
        data = await self.read_json(await self.http.get(f"{API}/sites", headers=self.bearer(token)))
        return [s["siteUrl"] for s in data.get("siteEntry", [])]

    async def top_queries(
        self, token: OAuthToken, site_url: str, *, days: int = 28, row_limit: int = 50
    ) -> list[dict[str, Any]]:
        end = date.today()
        start = end - timedelta(days=days)
        data = await self.read_json(
            await self.http.post(
                f"{API}/sites/{quote(site_url, safe='')}/searchAnalytics/query",
                json={
                    "startDate": start.isoformat(),
                    "endDate": end.isoformat(),
                    "dimensions": ["query"],
                    "rowLimit": row_limit,
                },
                headers=self.bearer(token),
            )
        )
        return [
            {
                "query": row["keys"][0],
                "clicks": row.get("clicks", 0),
                "impressions": row.get("impressions", 0),
                "ctr": row.get("ctr", 0),
                "position": row.get("position"),
            }
            for row in data.get("rows", [])
        ]
