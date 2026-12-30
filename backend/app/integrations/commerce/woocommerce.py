"""WooCommerce: read the store's products so agents can make posts about them.

The user connects with their site URL and a REST API consumer key and secret
(WooCommerce > Settings > Advanced > REST API, read access).
"""

from __future__ import annotations

from typing import Any

from app.integrations.base import Integration


class WooCommerce(Integration):
    name = "commerce.woocommerce"
    display_name = "WooCommerce"
    auth = "credentials"
    credential_fields = ("site_url", "consumer_key", "consumer_secret")
    docs_url = "https://woocommerce.github.io/woocommerce-rest-api-docs/"

    async def products(self, credentials: dict[str, str], per_page: int = 20) -> list[dict[str, Any]]:
        site = credentials["site_url"].rstrip("/")
        data = await self.read_json(
            await self.http.get(
                f"{site}/wp-json/wc/v3/products",
                params={"per_page": per_page, "orderby": "date", "order": "desc", "status": "publish"},
                auth=(credentials["consumer_key"], credentials["consumer_secret"]),
            )
        )
        return [
            {
                "id": str(p["id"]),
                "title": p.get("name"),
                "description": p.get("short_description") or p.get("description"),
                "url": p.get("permalink"),
                "image_url": (p.get("images") or [{}])[0].get("src"),
                "price": p.get("price"),
            }
            for p in data
        ]
