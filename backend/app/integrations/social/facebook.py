"""Facebook Pages: publish videos to a Page the user manages.

Setup: a Meta app with Facebook Login; set META_APP_ID and META_APP_SECRET.
After login the first Page the user manages is used (all Pages are saved in
token.extra["pages"] so the frontend can offer a choice later).
"""

from __future__ import annotations

from urllib.parse import urlencode

from app.integrations.base import IntegrationError, OAuthToken, PublishRequest, PublishResult, SocialPlatform

SCOPES = "pages_show_list,pages_read_engagement,pages_manage_posts,publish_video"


class Facebook(SocialPlatform):
    name = "social.facebook"
    display_name = "Facebook Pages"
    required_settings = ("meta_app_id", "meta_app_secret")
    docs_url = "https://developers.facebook.com/docs/video-api"

    @property
    def graph(self) -> str:
        return f"https://graph.facebook.com/{self.settings.meta_graph_version}"

    def authorization_url(self, state: str, redirect_uri: str) -> str:
        params = {"client_id": self.settings.meta_app_id, "redirect_uri": redirect_uri, "state": state, "scope": SCOPES}
        return f"https://www.facebook.com/{self.settings.meta_graph_version}/dialog/oauth?{urlencode(params)}"

    async def exchange_code(self, code: str, redirect_uri: str) -> OAuthToken:
        user = await self.read_json(
            await self.http.get(
                f"{self.graph}/oauth/access_token",
                params={
                    "client_id": self.settings.meta_app_id,
                    "client_secret": self.settings.meta_app_secret,
                    "redirect_uri": redirect_uri,
                    "code": code,
                },
            )
        )
        pages = await self.read_json(
            await self.http.get(
                f"{self.graph}/me/accounts",
                params={"fields": "id,name,access_token", "access_token": user["access_token"]},
            )
        )
        items = pages.get("data", [])
        if not items:
            raise IntegrationError("This Facebook account doesn't manage any Pages")
        page = items[0]
        return OAuthToken(
            access_token=page["access_token"],  # Page token: posts as the Page
            account_id=page["id"],
            account_name=page.get("name"),
            extra={"pages": [{"id": p["id"], "name": p.get("name")} for p in items]},
        )

    async def publish(self, token: OAuthToken, request: PublishRequest) -> PublishResult:
        data = await self.read_json(
            await self.http.post(
                f"https://graph-video.facebook.com/{self.settings.meta_graph_version}/{token.account_id}/videos",
                data={
                    "file_url": request.video_url,
                    "description": request.caption,
                    "title": request.title[:255],
                    "access_token": token.access_token,
                },
            )
        )
        video_id = data["id"]
        return PublishResult(
            platform="facebook",
            post_id=video_id,
            url=f"https://www.facebook.com/{token.account_id}/videos/{video_id}",
            status="processing",
        )
