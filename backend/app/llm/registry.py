"""The list of every AI model provider the backend can call.

To add a provider (for example ElevenLabs Music):
  1. add a file in llm/providers/<text|image|video>/ with a class that extends
     TextProvider, ImageProvider or VideoProvider
  2. add one line for it below
"""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.llm.base import ImageProvider, ProviderKind, TextProvider, VideoProvider
from app.llm.providers.image.gemini_image import GeminiImageProvider
from app.llm.providers.image.gpt_image import GPTImageProvider
from app.llm.providers.text.claude import ClaudeProvider
from app.llm.providers.text.gemini import GeminiProvider
from app.llm.providers.text.gpt import GPTProvider
from app.llm.providers.text.grok import GrokProvider
from app.llm.providers.text.perplexity import PerplexityProvider
from app.llm.providers.video.kling import KlingProvider
from app.llm.providers.video.runway import RunwayProvider
from app.llm.providers.video.veo import VeoProvider

PROVIDERS: dict[ProviderKind, dict[str, type]] = {
    "text": {
        "gpt": GPTProvider,
        "claude": ClaudeProvider,
        "gemini": GeminiProvider,
        "perplexity": PerplexityProvider,
        "grok": GrokProvider,
    },
    "image": {
        "gpt-image": GPTImageProvider,
        "gemini-image": GeminiImageProvider,
    },
    "video": {
        "runway": RunwayProvider,
        "veo": VeoProvider,
        "kling": KlingProvider,
    },
}


class UnknownProvider(KeyError):
    pass


class ProviderRegistry:
    """Creates each provider once and hands it out by name."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._classes: dict[ProviderKind, dict[str, type]] = {k: dict(v) for k, v in PROVIDERS.items()}
        self._instances: dict[tuple[str, str], Any] = {}

    def register(self, kind: ProviderKind, name: str, provider: type | Any) -> None:
        """Add or replace a provider. Accepts a class or a ready instance (handy in tests)."""
        if isinstance(provider, type):
            self._classes[kind][name] = provider
            self._instances.pop((kind, name), None)
        else:
            self._classes[kind][name] = type(provider)
            self._instances[(kind, name)] = provider

    def get(self, kind: ProviderKind, name: str) -> Any:
        if name not in self._classes.get(kind, {}):
            raise UnknownProvider(f"No {kind} provider called '{name}'. Known: {', '.join(self.names(kind))}")
        key = (kind, name)
        if key not in self._instances:
            self._instances[key] = self._classes[kind][name](self.settings)
        return self._instances[key]

    def text(self, name: str) -> TextProvider:
        return self.get("text", name)

    def image(self, name: str) -> ImageProvider:
        return self.get("image", name)

    def video(self, name: str) -> VideoProvider:
        return self.get("video", name)

    def names(self, kind: ProviderKind) -> list[str]:
        return list(self._classes.get(kind, {}))

    def kind_of(self, name: str) -> ProviderKind | None:
        for kind, classes in self._classes.items():
            if name in classes:
                return kind
        return None

    def catalog(self) -> list[dict[str, Any]]:
        """Every provider with whether its keys are set. Used by the Settings page."""
        rows = []
        for kind, classes in self._classes.items():
            for name in classes:
                provider = self.get(kind, name)
                rows.append(
                    {
                        "name": name,
                        "kind": kind,
                        "display_name": provider.display_name,
                        "configured": provider.is_configured(),
                        "default_model": provider.default_model or None,
                    }
                )
        return rows
