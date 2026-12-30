"""Fake model client and tools for agent tests (no backend, no API keys)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.llm_client import ImageReply, TextReply
from core.tools import Tools


class FakeLLM:
    """Answers each agent with a preset reply (a dict is sent as JSON). A list = one reply per call."""

    def __init__(self, replies: dict[str, Any] | None = None, citations: list[str] | None = None):
        self.replies = replies or {}
        self.citations = citations or []
        self.calls: list[dict[str, Any]] = []

    async def text(self, agent, choice, *, prompt=None, messages=None, system=None, max_tokens=2048, temperature=None,
                   search=None):
        self.calls.append({"agent": agent, "choice": choice, "prompt": prompt, "system": system, "search": search})
        reply = self.replies[agent]
        if isinstance(reply, list):
            reply = reply.pop(0) if len(reply) > 1 else reply[0]
        text = reply if isinstance(reply, str) else json.dumps(reply)
        return TextReply(text=text, provider=choice["provider"], model="fake-model", citations=list(self.citations))

    async def image(self, agent, choice, *, prompt, size="1024x1536"):
        self.calls.append({"agent": agent, "prompt": prompt})
        return ImageReply(images=[b"\x89PNG fake"], mime_type="image/png", provider=choice["provider"], model="fake-image")

    async def start_video(self, agent, choice, *, prompt, image_url=None, aspect_ratio="9:16", duration_seconds=8):
        self.calls.append({"agent": agent, "prompt": prompt, "duration": duration_seconds})
        return {"provider": choice["provider"], "model": "fake-video", "job_id": "vid-1", "status": "pending"}

    async def video_status(self, provider, job_id, model):
        return {"provider": provider, "model": model, "job_id": job_id, "status": "succeeded", "video_url": "https://gen.test/v.mp4"}

    async def download_video(self, provider, url):
        return b"generated-video"


class FakeTools(Tools):
    """Tools with fake integrations and a temp media folder; no backend needed."""

    def __init__(self, tmp_path: Path, integrations: dict[str, Any] | None = None):
        super().__init__(services=None, workspace_id="ws1", job_id="job1", media_dir=tmp_path / "media")
        self.fakes = integrations or {}
        self.published: list[list[str]] = []
        self.publish_result: tuple[dict, dict] = ({}, {})

    def integration(self, name):
        return self.fakes[name]

    async def token(self, name):
        return None

    async def publish(self, job, platforms):
        self.published.append(platforms)
        posted, errors = self.publish_result
        return {p: dict(v) for p, v in posted.items() if p in platforms}, {p: e for p, e in errors.items() if p in platforms}

    async def download(self, url):
        return b"downloaded:" + url.encode()
