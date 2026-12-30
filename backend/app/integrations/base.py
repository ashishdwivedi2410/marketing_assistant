"""Shared building blocks for every outside service the backend talks to."""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

import httpx

from app.core.config import Settings

AuthType = Literal["oauth2", "credentials", "app", "none"]


class IntegrationError(Exception):
    pass


class NotConfigured(IntegrationError):
    pass


class NotImplementedYet(IntegrationError):
    pass


@dataclass
class OAuthToken:
    access_token: str
    refresh_token: str | None = None
    expires_at: float | None = None
    scope: str | None = None
    account_id: str | None = None  # channel / page / user id on the platform
    account_name: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def expired(self, skew_seconds: int = 120) -> bool:
        return self.expires_at is not None and time.time() > self.expires_at - skew_seconds

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OAuthToken:
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class PublishRequest:
    video_url: str  # a public URL the platform can fetch (e.g. a presigned storage link)
    caption: str = ""
    title: str = ""
    tags: list[str] = field(default_factory=list)
    cover_url: str | None = None
    privacy: Literal["public", "private"] = "public"
    ai_generated: bool = True


@dataclass
class PublishResult:
    platform: str
    post_id: str
    url: str | None = None
    status: Literal["published", "processing"] = "published"


def expires_at(seconds: Any) -> float | None:
    try:
        return time.time() + int(seconds)
    except (TypeError, ValueError):
        return None


class Integration:
    name: str = ""  # registry key, e.g. "social.youtube"
    display_name: str = ""
    auth: AuthType = "none"
    implemented: bool = True
    required_settings: tuple[str, ...] = ()
    credential_fields: tuple[str, ...] = ()  # for auth="credentials": what the user types in
    docs_url: str = ""
    cache: Any = None  # set by the registry (app/services/cache.py); None = no caching

    def __init__(self, settings: Settings, http: httpx.AsyncClient | None = None):
        self.settings = settings
        self._http = http

    @property
    def http(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(timeout=60, follow_redirects=True)
        return self._http

    def is_configured(self) -> bool:
        return all(getattr(self.settings, s, "") for s in self.required_settings)

    def require_configured(self) -> None:
        if not self.is_configured():
            missing = ", ".join(s.upper() for s in self.required_settings if not getattr(self.settings, s, ""))
            raise NotConfigured(f"{self.display_name} is not configured: set {missing}")

    # --- OAuth (overridden by oauth2 integrations) -----------------------

    def authorization_url(self, state: str, redirect_uri: str) -> str:
        raise IntegrationError(f"{self.display_name} does not use OAuth")

    async def exchange_code(self, code: str, redirect_uri: str) -> OAuthToken:
        raise IntegrationError(f"{self.display_name} does not use OAuth")

    async def refresh(self, token: OAuthToken) -> OAuthToken:
        return token

    # --- helpers ---------------------------------------------------------

    @staticmethod
    def bearer(token: OAuthToken | str) -> dict[str, str]:
        value = token.access_token if isinstance(token, OAuthToken) else token
        return {"Authorization": f"Bearer {value}"}

    async def read_json(self, response: httpx.Response) -> Any:
        if response.is_error:
            raise IntegrationError(f"{self.display_name} API error {response.status_code}: {response.text[:500]}")
        return response.json() if response.content else {}

    async def cached(self, label: str, parts: Any, factory: Callable[[], Awaitable[Any]],
                     ttl_seconds: float | None = None) -> Any:
        """Reuses a recent result for the same lookup. parts must not contain secrets or tokens."""
        from app.services.cache import cached

        ttl = self.settings.cache_ttl_hours * 3600 if ttl_seconds is None else ttl_seconds
        if self.settings.cache_ttl_hours <= 0:
            ttl = 0
        return await cached(self.cache, f"{self.name}:{label}", parts, ttl, factory)

    async def fetch_bytes(self, url: str) -> bytes:
        response = await self.http.get(url)
        if response.is_error:
            raise IntegrationError(f"Could not download {url}: HTTP {response.status_code}")
        return response.content


class SocialPlatform(Integration):
    auth: AuthType = "oauth2"

    async def publish(self, token: OAuthToken, request: PublishRequest) -> PublishResult:
        raise NotImplementedYet(f"Publishing to {self.display_name} is not built yet")

    async def metrics(self, token: OAuthToken, post_id: str) -> dict[str, Any]:
        raise NotImplementedYet(f"Metrics from {self.display_name} are not built yet")


class PlannedMixin:
    """For integrations whose files exist but whose code comes in a later step."""

    implemented = False

    def authorization_url(self, state: str, redirect_uri: str) -> str:  # noqa: ARG002
        raise NotImplementedYet(f"{self.display_name} is planned but not built yet (see its README)")  # type: ignore[attr-defined]

    async def exchange_code(self, code: str, redirect_uri: str) -> OAuthToken:  # noqa: ARG002
        raise NotImplementedYet(f"{self.display_name} is planned but not built yet (see its README)")  # type: ignore[attr-defined]
