"""The one door to every AI model. The ai-agents call these routes (with
X-Internal-Key), so all model keys stay in the backend.

If a request names no provider, the agent's default from the catalog is used,
then any choice the user saved on the Settings page.
"""

import base64
from dataclasses import asdict
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.deps import get_services, user_or_agent
from app.llm.base import ImageRequest, Message, TextRequest, VideoRequest
from app.llm.router import ModelChoice
from app.services.agent_catalog import get_agent
from app.services.container import Services

router = APIRouter(prefix="/llm", tags=["llm"])


class MessageIn(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChoiceIn(BaseModel):
    agent: str
    provider: str | None = None
    fallback: str | None = None
    model: str | None = None


class TextIn(ChoiceIn):
    prompt: str | None = None
    messages: list[MessageIn] | None = None
    system: str | None = None
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_tokens: int = Field(default=2048, ge=1, le=64000)
    search: dict[str, Any] | None = None  # live search options (Grok); see llm/providers/text/grok.py


class ImageIn(ChoiceIn):
    prompt: str
    size: str = "1024x1536"


class VideoIn(ChoiceIn):
    prompt: str
    image_url: str | None = None
    aspect_ratio: Literal["16:9", "9:16"] = "9:16"
    duration_seconds: int = Field(default=8, ge=2, le=15)


def default_choice(body: ChoiceIn, kind: str) -> ModelChoice:
    if body.provider:
        return ModelChoice(provider=body.provider, fallback=body.fallback)
    agent = get_agent(body.agent)
    if not agent or agent["kind"] != kind or not agent["default"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Name a {kind} provider for agent '{body.agent}'")
    return ModelChoice(provider=agent["default"]["provider"], fallback=agent["default"]["fallback"])


@router.post("/text")
async def text(body: TextIn, services: Services = Depends(get_services), caller: dict = Depends(user_or_agent)) -> dict[str, Any]:
    if body.messages:
        messages = [Message(m.role, m.content) for m in body.messages]
    elif body.prompt:
        messages = [Message("user", body.prompt)]
    else:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Send a prompt or messages")
    request = TextRequest(messages=messages, system=body.system, model=body.model,
                          temperature=body.temperature, max_tokens=body.max_tokens, search=body.search)
    result = await services.router.generate_text(body.agent, request, default_choice(body, "text"), caller["workspace_id"])
    return asdict(result)


@router.post("/image")
async def image(body: ImageIn, services: Services = Depends(get_services), caller: dict = Depends(user_or_agent)) -> dict[str, Any]:
    request = ImageRequest(prompt=body.prompt, size=body.size, model=body.model)
    result = await services.router.generate_image(body.agent, request, default_choice(body, "image"), caller["workspace_id"])
    return {
        "provider": result.provider,
        "model": result.model,
        "mime_type": result.mime_type,
        "images_base64": [base64.b64encode(img).decode() for img in result.images],
    }


@router.post("/video")
async def video(body: VideoIn, services: Services = Depends(get_services), caller: dict = Depends(user_or_agent)) -> dict[str, Any]:
    request = VideoRequest(prompt=body.prompt, image_url=body.image_url, aspect_ratio=body.aspect_ratio,
                           duration_seconds=body.duration_seconds, model=body.model)
    job = await services.router.start_video(body.agent, request, default_choice(body, "video"), caller["workspace_id"])
    return asdict(job)


@router.get("/video/{provider}/{job_id:path}")
async def video_status(
    provider: str, job_id: str, model: str, services: Services = Depends(get_services), _: dict = Depends(user_or_agent)
) -> dict[str, Any]:
    return asdict(await services.router.video_status(provider, job_id, model))
