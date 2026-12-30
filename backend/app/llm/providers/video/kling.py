"""Kling (Kuaishou) video generation: text-to-video and image-to-video.

Uses Kling's current API, where the model version is part of the URL and you
sign in with an API key.

Env: KLING_API_KEY, KLING_MODEL (default "kling-4.0"; also "kling-4.0-flash",
which is faster and 720p, or "kling-4.5-preview"), KLING_BASE_URL (default the
global endpoint https://api-singapore.klingai.com), KLING_RESOLUTION (720p,
1080p or 4k). Kling keeps finished videos for 30 days; the worker copies each
one to storage.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import Settings
from app.llm.base import ProviderError, ProviderNotConfigured, VideoJob, VideoProvider, VideoRequest

STATUS = {"submitted": "pending", "processing": "running", "succeeded": "succeeded", "failed": "failed"}
MIN_SECONDS, MAX_SECONDS = 3, 30


class KlingProvider(VideoProvider):
    name = "kling"
    display_name = "Kling"

    def __init__(self, settings: Settings, http: httpx.AsyncClient | None = None):
        super().__init__(settings)
        self._http = http

    def is_configured(self) -> bool:
        return bool(self.settings.kling_api_key)

    @property
    def default_model(self) -> str:
        return self.settings.kling_model

    @property
    def http(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds)
        return self._http

    async def start(self, request: VideoRequest) -> VideoJob:
        model = self.resolve_model(request.model)
        settings = {
            "resolution": self.settings.kling_resolution,
            "duration": max(MIN_SECONDS, min(MAX_SECONDS, int(request.duration_seconds))),
        }
        options = {"watermark_info": {"enabled": False}}
        if request.image_url:
            path = f"/image-to-video/{model}"
            body: dict[str, Any] = {
                "contents": [{"type": "prompt", "text": request.prompt}, {"type": "first_frame", "url": request.image_url}],
                "settings": settings,
                "options": options,
            }
        else:
            path = f"/text-to-video/{model}"
            body = {"prompt": request.prompt, "settings": {**settings, "aspect_ratio": request.aspect_ratio}, "options": options}

        data = await self._call("POST", path, json=body)
        task_id = (data or {}).get("id")
        if not task_id:
            raise ProviderError(self.name, "Kling didn't return a task id")
        return VideoJob(provider=self.name, model=model, job_id=str(task_id), status=STATUS.get(data.get("status"), "pending"))

    async def status(self, job_id: str, model: str) -> VideoJob:
        data = await self._call("GET", "/tasks", params={"task_ids": job_id})
        tasks = data if isinstance(data, list) else [data] if data else []
        task = next((t for t in tasks if str(t.get("id")) == job_id), tasks[0] if len(tasks) == 1 else None)
        if task is None:
            raise ProviderError(self.name, f"task {job_id} not found", retryable=False)

        job = VideoJob(provider=self.name, model=model, job_id=job_id, status=STATUS.get(task.get("status"), "running"))
        if job.status == "succeeded":
            job.video_url = next((o.get("url") for o in task.get("outputs") or [] if o.get("type") == "video"), None)
            if not job.video_url:
                job.status, job.error = "failed", "Kling finished without a video"
        elif job.status == "failed":
            job.error = task.get("message") or "failed"
        return job

    async def _call(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self.settings.kling_api_key:
            raise ProviderNotConfigured(self.name, "KLING_API_KEY")
        url = self.settings.kling_base_url.rstrip("/") + path
        try:
            response = await self.http.request(method, url, headers={"Authorization": f"Bearer {self.settings.kling_api_key}"}, **kwargs)
        except httpx.HTTPError as exc:
            raise ProviderError(self.name, f"request failed: {exc}") from exc
        try:
            body = response.json()
        except ValueError:
            body = {}
        if response.is_error or body.get("code") not in (0, None):
            message = body.get("message") or response.text[:300]
            retryable = response.status_code == 429 or response.status_code >= 500
            raise ProviderError(self.name, f"HTTP {response.status_code}: {message}", retryable=retryable)
        return body.get("data")
