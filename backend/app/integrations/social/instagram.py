"""Instagram: publish Reels and read their insights.

Uses the Instagram API with Instagram Login (professional accounts only).
Setup: create a Meta app with the Instagram product, set INSTAGRAM_APP_ID and
INSTAGRAM_APP_SECRET. Publishing for accounts you don't own needs Meta App
Review and Business Verification (see README.md).
"""

from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import urlencode

from app.integrations.base import (
    IntegrationError,
    OAuthToken,
    PublishRequest,
    PublishResult,
    SocialPlatform,
    expires_at,
)

AUTHORIZE_URL = "https://www.instagram.com/oauth/authorize"
SHORT_TOKEN_URL = "https://api.instagram.com/oauth/access_token"
GRAPH = "https://graph.instagram.com"
SCOPES = "instagram_business_basic,instagram_business_content_publish,instagram_business_manage_insights"
INSIGHT_METRICS = "views,reach,likes,comments,shares,saved"


class Instagram(SocialPlatform):
    name = "social.instagram"
    display_name = "Instagram"
    required_settings = ("instagram_app_id", "instagram_app_secret")
    docs_url = "https://developers.facebook.com/docs/instagram-platform/content-publishing"
    poll_seconds = 5.0
    poll_attempts = 60  # about 5 minutes for the video to process

    @property
    def graph(self) -> str:
        return f"{GRAPH}/{self.settings.meta_graph_version}"

    def authorization_url(self, state: str, redirect_uri: str) -> str:
        params = {
            "client_id": self.settings.instagram_app_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": SCOPES,
            "state": state,
        }
        return f"{AUTHORIZE_URL}?{urlencode(params)}"

    async def exchange_code(self, code: str, redirect_uri: str) -> OAuthToken:
        short = await self.read_json(
            await self.http.post(
                SHORT_TOKEN_URL,
                data={
                    "client_id": self.settings.instagram_app_id,
                    "client_secret": self.settings.instagram_app_secret,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri,
                    "code": code,
                },
            )
        )
        if "data" in short:  # some API versions wrap the result in a list
            short = short["data"][0]
        long_lived = await self.read_json(
            await self.http.get(
                f"{GRAPH}/access_token",
                params={
                    "grant_type": "ig_exchange_token",
                    "client_secret": self.settings.instagram_app_secret,
                    "access_token": short["access_token"],
                },
            )
        )
        token = OAuthToken(access_token=long_lived["access_token"], expires_at=expires_at(long_lived.get("expires_in")))
        profile = await self.read_json(
            await self.http.get(f"{self.graph}/me", params={"fields": "user_id,username"}, headers=self.bearer(token))
        )
        token.account_id = str(profile.get("user_id") or short.get("user_id"))
        token.account_name = profile.get("username")
        return token

    async def refresh(self, token: OAuthToken) -> OAuthToken:
        data = await self.read_json(
            await self.http.get(
                f"{GRAPH}/refresh_access_token",
                params={"grant_type": "ig_refresh_token", "access_token": token.access_token},
            )
        )
        token.access_token = data["access_token"]
        token.expires_at = expires_at(data.get("expires_in"))
        return token

    async def publish(self, token: OAuthToken, request: PublishRequest) -> PublishResult:
        """Create a Reel container, wait until Instagram has processed it, then publish."""
        if not token.account_id:
            raise IntegrationError("Instagram account id missing; reconnect the account")
        params: dict[str, Any] = {
            "media_type": "REELS",
            "video_url": request.video_url,
            "caption": request.caption[:2200],
            "share_to_feed": "true",
            "is_ai_generated": "true" if request.ai_generated else "false",
        }
        if request.cover_url:
            params["cover_url"] = request.cover_url
        container = await self.read_json(
            await self.http.post(f"{self.graph}/{token.account_id}/media", params=params, headers=self.bearer(token))
        )
        container_id = container["id"]

        for _ in range(self.poll_attempts):
            status = await self.read_json(
                await self.http.get(f"{self.graph}/{container_id}", params={"fields": "status_code"}, headers=self.bearer(token))
            )
            code = status.get("status_code")
            if code == "FINISHED":
                break
            if code in ("ERROR", "EXPIRED"):
                raise IntegrationError(f"Instagram could not process the video (status {code})")
            await asyncio.sleep(self.poll_seconds)
        else:
            raise IntegrationError("Instagram is still processing the video; try publishing again later")

        published = await self.read_json(
            await self.http.post(
                f"{self.graph}/{token.account_id}/media_publish",
                json={"creation_id": container_id},
                headers=self.bearer(token),
            )
        )
        media_id = published["id"]
        link = await self.read_json(
            await self.http.get(f"{self.graph}/{media_id}", params={"fields": "permalink"}, headers=self.bearer(token))
        )
        return PublishResult(platform="instagram", post_id=media_id, url=link.get("permalink"))

    async def metrics(self, token: OAuthToken, post_id: str) -> dict[str, Any]:
        data = await self.read_json(
            await self.http.get(f"{self.graph}/{post_id}/insights", params={"metric": INSIGHT_METRICS}, headers=self.bearer(token))
        )
        result: dict[str, Any] = {}
        for metric in data.get("data", []):
            if "total_value" in metric:
                result[metric["name"]] = metric["total_value"].get("value")
            elif metric.get("values"):
                result[metric["name"]] = metric["values"][0].get("value")
        return result
