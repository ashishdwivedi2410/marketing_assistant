"""How agents reach AI models. Always through the backend, so API keys never live here.

Two ways to connect, same methods:
  InProcessLLM  the backend worker runs the pipeline and passes its `services`;
                calls go straight to the backend's model router (normal use).
  HttpLLM       run agents on their own against a running backend, using
                POST /api/llm/* with X-Internal-Key (handy for trying one agent).
"""

from __future__ import annotations

import base64
from dataclasses import asdict, dataclass, field
from typing import Any, Protocol


@dataclass
class TextReply:
    text: str
    provider: str
    model: str
    citations: list[str] = field(default_factory=list)


@dataclass
class ImageReply:
    images: list[bytes]
    mime_type: str
    provider: str
    model: str


class LLMClient(Protocol):
    async def text(self, agent: str, choice: dict[str, Any], *, prompt: str | None = None,
                   messages: list[dict[str, str]] | None = None, system: str | None = None,
                   max_tokens: int = 2048, temperature: float | None = None,
                   search: dict[str, Any] | None = None) -> TextReply: ...

    async def image(self, agent: str, choice: dict[str, Any], *, prompt: str, size: str = "1024x1536") -> ImageReply: ...

    async def start_video(self, agent: str, choice: dict[str, Any], *, prompt: str, image_url: str | None = None,
                          aspect_ratio: str = "9:16", duration_seconds: int = 8) -> dict[str, Any]: ...

    async def video_status(self, provider: str, job_id: str, model: str) -> dict[str, Any]: ...

    async def download_video(self, provider: str, url: str) -> bytes: ...


class InProcessLLM:
    def __init__(self, services: Any, workspace_id: str | None):
        self.services = services
        self.workspace_id = workspace_id

    async def text(self, agent, choice, *, prompt=None, messages=None, system=None, max_tokens=2048, temperature=None,
                   search=None):
        from app.llm.base import Message, TextRequest
        from app.llm.router import ModelChoice

        msgs = [Message(m["role"], m["content"]) for m in messages] if messages else [Message("user", prompt or "")]
        request = TextRequest(messages=msgs, system=system, max_tokens=max_tokens, temperature=temperature, search=search)
        result = await self.services.router.generate_text(agent, request, ModelChoice(**choice), self.workspace_id)
        return TextReply(result.text, result.provider, result.model, list(result.citations))

    async def image(self, agent, choice, *, prompt, size="1024x1536"):
        from app.llm.base import ImageRequest
        from app.llm.router import ModelChoice

        result = await self.services.router.generate_image(agent, ImageRequest(prompt=prompt, size=size), ModelChoice(**choice), self.workspace_id)
        return ImageReply(result.images, result.mime_type, result.provider, result.model)

    async def start_video(self, agent, choice, *, prompt, image_url=None, aspect_ratio="9:16", duration_seconds=8):
        from app.llm.base import VideoRequest
        from app.llm.router import ModelChoice

        request = VideoRequest(prompt=prompt, image_url=image_url, aspect_ratio=aspect_ratio, duration_seconds=duration_seconds)
        job = await self.services.router.start_video(agent, request, ModelChoice(**choice), self.workspace_id)
        return asdict(job)

    async def video_status(self, provider, job_id, model):
        return asdict(await self.services.router.video_status(provider, job_id, model))

    async def download_video(self, provider, url):
        return await self.services.providers.video(provider).download(url)


class HttpLLM:
    def __init__(self, base_url: str, internal_key: str, workspace_id: str, http: Any = None):
        import httpx

        self.base_url = base_url.rstrip("/")
        self.headers = {"X-Internal-Key": internal_key, "X-Workspace-Id": workspace_id}
        self.http = http or httpx.AsyncClient(timeout=300)

    async def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        response = await self.http.post(f"{self.base_url}/api/llm/{path}", json=body, headers=self.headers)
        response.raise_for_status()
        return response.json()

    async def text(self, agent, choice, *, prompt=None, messages=None, system=None, max_tokens=2048, temperature=None,
                   search=None):
        body = {"agent": agent, **_choice(choice), "prompt": prompt, "messages": messages, "system": system,
                "max_tokens": max_tokens, "temperature": temperature, "search": search}
        data = await self._post("text", body)
        return TextReply(data["text"], data["provider"], data["model"], data.get("citations", []))

    async def image(self, agent, choice, *, prompt, size="1024x1536"):
        data = await self._post("image", {"agent": agent, **_choice(choice), "prompt": prompt, "size": size})
        return ImageReply([base64.b64decode(i) for i in data["images_base64"]], data["mime_type"], data["provider"], data["model"])

    async def start_video(self, agent, choice, *, prompt, image_url=None, aspect_ratio="9:16", duration_seconds=8):
        return await self._post("video", {"agent": agent, **_choice(choice), "prompt": prompt, "image_url": image_url,
                                          "aspect_ratio": aspect_ratio, "duration_seconds": duration_seconds})

    async def video_status(self, provider, job_id, model):
        response = await self.http.get(f"{self.base_url}/api/llm/video/{provider}/{job_id}", params={"model": model}, headers=self.headers)
        response.raise_for_status()
        return response.json()

    async def download_video(self, provider, url):
        response = await self.http.get(url, follow_redirects=True)
        response.raise_for_status()
        return response.content


def _choice(choice: dict[str, Any]) -> dict[str, Any]:
    return {k: choice.get(k) for k in ("provider", "fallback", "model")}
