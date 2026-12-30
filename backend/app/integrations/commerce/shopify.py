"""Shopify: read the store's products so agents can make posts about them.

The user connects with their shop domain and an Admin API access token from a
custom app (Settings > Apps and sales channels > Develop apps), with the
read_products scope. SHOPIFY_API_VERSION picks the Admin API version.
"""

from __future__ import annotations

from typing import Any

from app.integrations.base import Integration, IntegrationError

PRODUCTS_QUERY = """
query Products($first: Int!) {
  products(first: $first, sortKey: UPDATED_AT, reverse: true) {
    edges { node {
      id title handle description onlineStoreUrl
      featuredImage { url }
      priceRangeV2 { minVariantPrice { amount currencyCode } }
    } }
  }
}
"""


class Shopify(Integration):
    name = "commerce.shopify"
    display_name = "Shopify"
    auth = "credentials"
    credential_fields = ("shop_domain", "access_token")
    docs_url = "https://shopify.dev/docs/api/admin-graphql"

    async def products(self, credentials: dict[str, str], first: int = 20) -> list[dict[str, Any]]:
        shop = credentials["shop_domain"].removeprefix("https://").rstrip("/")
        data = await self.read_json(
            await self.http.post(
                f"https://{shop}/admin/api/{self.settings.shopify_api_version}/graphql.json",
                json={"query": PRODUCTS_QUERY, "variables": {"first": first}},
                headers={"X-Shopify-Access-Token": credentials["access_token"]},
            )
        )
        if data.get("errors"):
            raise IntegrationError(f"Shopify error: {data['errors']}")
        products = []
        for edge in data.get("data", {}).get("products", {}).get("edges", []):
            node = edge["node"]
            price = (node.get("priceRangeV2") or {}).get("minVariantPrice") or {}
            products.append(
                {
                    "id": node["id"],
                    "title": node.get("title"),
                    "description": node.get("description"),
                    "url": node.get("onlineStoreUrl"),
                    "image_url": (node.get("featuredImage") or {}).get("url"),
                    "price": price.get("amount"),
                    "currency": price.get("currencyCode"),
                }
            )
        return products
