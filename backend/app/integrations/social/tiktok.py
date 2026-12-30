"""TikTok: publish videos with the Content Posting API (Direct Post).

Setup: a TikTok developer app with Login Kit + Content Posting API; set
TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET. Until TikTok audits your app,
every post is private (see README.md). Videos are pulled from a URL, so the
storage domain must be verified in the TikTok developer portal.
"""

from __future__ import annotations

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

AUTHORIZE_URL = "https://www.tiktok.com/v2/auth/authorize/"
API = "https://open.tiktokapis.com/v2"
SCOPES = "user.info.basic,video.publish"


class TikTok(SocialPlatform):
    name = "social.tiktok"
    display_name = "TikTok"
    required_settings = ("tiktok_client_key", "tiktok_client_secret")
    docs_url = "https://developers.tiktok.com/doc/content-posting-api-get-started"

    def authorization_url(self, state: str, redirect_uri: str) -> str:
        params = {
            "client_key": self.settings.tiktok_client_key,
            "scope": SCOPES,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "state": state,
        }
        return f"{AUTHORIZE_URL}?{urlencode(params)}"

    async def _token_request(self, data: dict[str, str]) -> OAuthToken:
        body = await self.read_json(
            await self.http.post(
                f"{API}/oauth/token/",
                data={"client_key": self.settings.tiktok_client_key, "client_secret": self.settings.tiktok_client_secret, **data},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        )
        if "access_token" not in body:
            raise IntegrationError(f"TikTok login failed: {body}")
        return OAuthToken(
            access_token=body["access_token"],
            refresh_token=body.get("refresh_token"),
            expires_at=expires_at(body.get("expires_in")),
            scope=body.get("scope"),
            account_id=body.get("open_id"),
        )

    async def exchange_code(self, code: str, redirect_uri: str) -> OAuthToken:
        return await self._token_request({"code": code, "grant_type": "authorization_code", "redirect_uri": redirect_uri})

    async def refresh(self, token: OAuthToken) -> OAuthToken:
        if not token.refresh_token:
            return token
        fresh = await self._token_request({"grant_type": "refresh_token", "refresh_token": token.refresh_token})
        fresh.account_id = fresh.account_id or token.account_id
        return fresh

    async def _post(self, token: OAuthToken, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = await self.read_json(
            await self.http.post(
                f"{API}{path}",
                json=payload,
                headers={**self.bearer(token), "Content-Type": "application/json; charset=UTF-8"},
            )
        )
        error = body.get("error", {})
        if error.get("code") not in (None, "ok"):
            raise IntegrationError(f"TikTok error {error.get('code')}: {error.get('message')}")
        return body.get("data", {})

    async def publish(self, token: OAuthToken, request: PublishRequest) -> PublishResult:
        creator = await self._post(token, "/post/publish/creator_info/query/", {})
        options = creator.get("privacy_level_options", [])
        wants_public = request.privacy == "public" and "PUBLIC_TO_EVERYONE" in options
        privacy = "PUBLIC_TO_EVERYONE" if wants_public else "SELF_ONLY"
        data = await self._post(
            token,
            "/post/publish/video/init/",
            {
                "post_info": {
                    "title": request.caption[:2200],
                    "privacy_level": privacy,
                    "disable_comment": False,
                    "disable_duet": False,
                    "disable_stitch": False,
                },
                "source_info": {"source": "PULL_FROM_URL", "video_url": request.video_url},
            },
        )
        return PublishResult(platform="tiktok", post_id=data["publish_id"], status="processing")

    async def publish_status(self, token: OAuthToken, publish_id: str) -> dict[str, Any]:
        return await self._post(token, "/post/publish/status/fetch/", {"publish_id": publish_id})
