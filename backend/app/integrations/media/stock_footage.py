"""Stock footage: free B-roll clips from Pexels.

Env: PEXELS_API_KEY. Used by the B-Roll agent before it falls back to
generating clips with Runway or Veo.
"""

from __future__ import annotations

from typing import Any, Literal

from app.integrations.base import Integration

API = "https://api.pexels.com/videos"


class StockFootage(Integration):
    name = "media.stock_footage"
    display_name = "Stock footage (Pexels)"
    auth = "app"
    required_settings = ("pexels_api_key",)
    docs_url = "https://www.pexels.com/api/documentation/#videos-search"

    async def search(
        self, query: str, *, orientation: Literal["portrait", "landscape", "square"] = "portrait", per_page: int = 10
    ) -> list[dict[str, Any]]:
        """Portrait clips for a query. Stock results barely change, so they're reused for a day."""
        self.require_configured()
        return await self.cached("search", [query, orientation, per_page],
                                 lambda: self._search(query, orientation, per_page), ttl_seconds=24 * 3600)

    async def _search(self, query: str, orientation: str, per_page: int) -> list[dict[str, Any]]:
        data = await self.read_json(
            await self.http.get(
                f"{API}/search",
                params={"query": query, "orientation": orientation, "per_page": per_page},
                headers={"Authorization": self.settings.pexels_api_key},
            )
        )
        clips = []
        for video in data.get("videos", []):
            files = sorted(video.get("video_files", []), key=lambda f: (f.get("height") or 0), reverse=True)
            best = next((f for f in files if (f.get("height") or 0) <= 1920), files[0] if files else None)
            clips.append(
                {
                    "id": video["id"],
                    "page_url": video.get("url"),
                    "duration": video.get("duration"),
                    "video_url": best.get("link") if best else None,
                    "width": best.get("width") if best else None,
                    "height": best.get("height") if best else None,
                    "credit": (video.get("user") or {}).get("name"),
                }
            )
        return clips
