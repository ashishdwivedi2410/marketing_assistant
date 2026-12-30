"""Every integration by name. The names match what agents list in connect.py."""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.integrations.base import Integration
from app.integrations.commerce.shopify import Shopify
from app.integrations.commerce.woocommerce import WooCommerce
from app.integrations.google.search_console import SearchConsole
from app.integrations.google.trends import GoogleTrends
from app.integrations.media.avatar import Avatar
from app.integrations.media.lipsync import LipSync
from app.integrations.media.stock_footage import StockFootage
from app.integrations.media.transcribe import Transcribe
from app.integrations.media.voice import Voice
from app.integrations.social.facebook import Facebook
from app.integrations.social.instagram import Instagram
from app.integrations.social.linkedin import LinkedIn
from app.integrations.social.pinterest import Pinterest
from app.integrations.social.tiktok import TikTok
from app.integrations.social.x import X
from app.integrations.social.youtube import YouTube
from app.integrations.sources.reddit import Reddit
from app.integrations.storage.s3 import S3Storage

INTEGRATIONS: dict[str, type[Integration]] = {
    cls.name: cls
    for cls in (
        YouTube, Instagram, Facebook, TikTok, X, LinkedIn, Pinterest,
        Shopify, WooCommerce,
        GoogleTrends, SearchConsole,
        Reddit,
        Avatar, Voice, LipSync, StockFootage, Transcribe,
        S3Storage,
    )
}

# Short names used in URLs and job.platforms ("youtube" -> "social.youtube", "shopify" -> "commerce.shopify").
PLATFORM_ALIASES = {name.split(".", 1)[1]: name for name in INTEGRATIONS}
assert len(PLATFORM_ALIASES) == len(INTEGRATIONS), "two integrations share a short name"


class UnknownIntegration(KeyError):
    pass


class IntegrationRegistry:
    def __init__(self, settings: Settings, cache: Any = None):
        self.settings = settings
        self.cache = cache
        self._instances: dict[str, Integration] = {}

    def resolve_name(self, name: str) -> str:
        full = PLATFORM_ALIASES.get(name, name)
        if full not in INTEGRATIONS:
            raise UnknownIntegration(f"No integration called '{name}'")
        return full

    def get(self, name: str) -> Any:
        full = self.resolve_name(name)
        if full not in self._instances:
            instance = INTEGRATIONS[full](self.settings)
            instance.cache = self.cache
            self._instances[full] = instance
        return self._instances[full]

    def set(self, name: str, instance: Integration) -> None:
        """Replace an integration instance (used in tests)."""
        self._instances[self.resolve_name(name)] = instance

    def all(self) -> list[Integration]:
        return [self.get(name) for name in INTEGRATIONS]
