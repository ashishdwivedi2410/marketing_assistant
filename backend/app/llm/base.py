"""Shared types and interfaces for every AI model provider.

Three kinds of provider, one interface each:
  TextProvider   GPT, Claude, Gemini, Perplexity, Grok -> generate(TextRequest) -> TextResult
  ImageProvider  GPT Image, Gemini Image              -> generate(ImageRequest) -> ImageResult
  VideoProvider  Runway, Veo, Kling                    -> start(VideoRequest) -> VideoJob, status(...) -> VideoJob

Agents never import a provider directly. They go through llm/router.py, which
picks the provider for that agent and falls back to a second one on failure.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Literal

from app.core.config import Settings

Role = Literal["system", "user", "assistant"]
AspectRatio = Literal["16:9", "9:16"]
VideoStatus = Literal["pending", "running", "succeeded", "failed"]
ProviderKind = Literal["text", "image", "video"]


# --- Errors --------------------------------------------------------------


class ProviderError(Exception):
    """A provider call failed. The router tries the fallback provider next."""

    def __init__(self, provider: str, message: str, *, retryable: bool = True):
        super().__init__(f"[{provider}] {message}")
        self.provider = provider
        self.retryable = retryable


class ProviderNotConfigured(ProviderError):
    def __init__(self, provider: str, missing: str):
        super().__init__(provider, f"not configured: set {missing}", retryable=False)


# --- Requests and results ------------------------------------------------


@dataclass
class Message:
    role: Role
    content: str


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class TextRequest:
    messages: list[Message]
    system: str | None = None
    model: str | None = None  # None = provider's default model from .env
    temperature: float | None = None  # None = provider default; ignored where unsupported
    max_tokens: int = 2048
    # Live search, for providers that can search while answering (Grok). Others ignore it.
    # None = the provider's default; {} = no search; {"x": {...}, "web": {...}} = these tools with
    # these options. See llm/providers/text/grok.py for the options.
    search: dict[str, Any] | None = None

    @classmethod
    def from_prompt(cls, prompt: str, system: str | None = None, **kwargs: Any) -> TextRequest:
        return cls(messages=[Message("user", prompt)], system=system, **kwargs)


@dataclass
class TextResult:
    text: str
    provider: str
    model: str
    usage: Usage = field(default_factory=Usage)
    citations: list[str] = field(default_factory=list)  # source URLs (Perplexity, Grok)


@dataclass
class ImageRequest:
    prompt: str
    size: str = "1024x1536"  # portrait, fits a 9:16 cover
    model: str | None = None


@dataclass
class ImageResult:
    images: list[bytes]
    mime_type: str
    provider: str
    model: str


@dataclass
class VideoRequest:
    prompt: str
    image_url: str | None = None  # optional first frame
    aspect_ratio: AspectRatio = "9:16"
    duration_seconds: int = 8
    model: str | None = None


@dataclass
class VideoJob:
    provider: str
    model: str
    job_id: str
    status: VideoStatus
    video_url: str | None = None  # temporary provider URL: copy it to storage when done
    error: str | None = None

    @property
    def done(self) -> bool:
        return self.status in ("succeeded", "failed")


# --- Provider interfaces -------------------------------------------------


class _Provider(ABC):
    name: str = ""
    kind: ProviderKind
    display_name: str = ""

    def __init__(self, settings: Settings):
        self.settings = settings

    @abstractmethod
    def is_configured(self) -> bool: ...

    @property
    @abstractmethod
    def default_model(self) -> str: ...

    def resolve_model(self, model: str | None) -> str:
        return model or self.default_model


class TextProvider(_Provider):
    kind: ProviderKind = "text"

    @abstractmethod
    async def generate(self, request: TextRequest) -> TextResult: ...

    async def stream(self, request: TextRequest) -> AsyncIterator[str]:
        """Default: one chunk with the full answer. Providers can override."""
        result = await self.generate(request)
        yield result.text


class ImageProvider(_Provider):
    kind: ProviderKind = "image"

    @abstractmethod
    async def generate(self, request: ImageRequest) -> ImageResult: ...


class VideoProvider(_Provider):
    kind: ProviderKind = "video"

    @abstractmethod
    async def start(self, request: VideoRequest) -> VideoJob: ...

    @abstractmethod
    async def status(self, job_id: str, model: str) -> VideoJob: ...

    async def download(self, video_url: str) -> bytes:
        """Fetch a finished video so the worker can copy it to storage."""
        import httpx

        async with httpx.AsyncClient(follow_redirects=True, timeout=120) as http:
            response = await http.get(video_url)
            response.raise_for_status()
            return response.content
