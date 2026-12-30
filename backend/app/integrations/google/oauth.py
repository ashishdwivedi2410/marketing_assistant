"""Google sign-in (OAuth 2.0), shared by YouTube and Search Console."""

from __future__ import annotations

import time
from urllib.parse import urlencode

from app.integrations.base import OAuthToken, expires_at

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"


class GoogleOAuthMixin:
    scopes: tuple[str, ...] = ()
    required_settings = ("google_client_id", "google_client_secret")

    def authorization_url(self, state: str, redirect_uri: str) -> str:
        params = {
            "client_id": self.settings.google_client_id,  # type: ignore[attr-defined]
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.scopes),
            "access_type": "offline",  # gives a refresh token
            "prompt": "consent",
            "include_granted_scopes": "true",
            "state": state,
        }
        return f"{AUTH_URL}?{urlencode(params)}"

    async def exchange_code(self, code: str, redirect_uri: str) -> OAuthToken:
        response = await self.http.post(  # type: ignore[attr-defined]
            TOKEN_URL,
            data={
                "code": code,
                "client_id": self.settings.google_client_id,  # type: ignore[attr-defined]
                "client_secret": self.settings.google_client_secret,  # type: ignore[attr-defined]
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        data = await self.read_json(response)  # type: ignore[attr-defined]
        return OAuthToken(
            access_token=data["access_token"],
            refresh_token=data.get("refresh_token"),
            expires_at=expires_at(data.get("expires_in")),
            scope=data.get("scope"),
        )

    async def refresh(self, token: OAuthToken) -> OAuthToken:
        if not token.refresh_token:
            return token
        response = await self.http.post(  # type: ignore[attr-defined]
            TOKEN_URL,
            data={
                "client_id": self.settings.google_client_id,  # type: ignore[attr-defined]
                "client_secret": self.settings.google_client_secret,  # type: ignore[attr-defined]
                "refresh_token": token.refresh_token,
                "grant_type": "refresh_token",
            },
        )
        data = await self.read_json(response)  # type: ignore[attr-defined]
        token.access_token = data["access_token"]
        token.expires_at = expires_at(data.get("expires_in")) or time.time() + 3600
        return token
