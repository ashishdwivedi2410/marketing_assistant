"""Runway video generation (Gen-4.5 and the other models Runway hosts, including Veo 3.1).

Env: RUNWAYML_API_SECRET, RUNWAY_MODEL (default "gen4.5").
Runway's output URLs expire after 24-48 hours, so the worker copies each
finished video to storage (see workers/jobs.py).
"""

from __future__ import annotations

import runwayml
from runwayml import AsyncRunwayML

from app.core.config import Settings
from app.llm.base import ProviderError, ProviderNotConfigured, VideoJob, VideoProvider, VideoRequest

# Our aspect ratio -> Runway's pixel ratio. Gen-4.5 accepts these two.
RATIOS = {"9:16": "720:1280", "16:9": "1280:720"}

STATUS = {
    "PENDING": "pending",
    "THROTTLED": "pending",  # queued on Runway's side, not an error
    "RUNNING": "running",
    "SUCCEEDED": "succeeded",
    "FAILED": "failed",
    "CANCELLED": "failed",
}


class RunwayProvider(VideoProvider):
    name = "runway"
    display_name = "Runway"

    def __init__(self, settings: Settings, client: AsyncRunwayML | None = None):
        super().__init__(settings)
        self._client = client

    def is_configured(self) -> bool:
        return self._client is not None or bool(self.settings.runwayml_api_secret)

    @property
    def default_model(self) -> str:
        return self.settings.runway_model

    @property
    def client(self) -> AsyncRunwayML:
        if self._client is None:
            if not self.settings.runwayml_api_secret:
                raise ProviderNotConfigured(self.name, "RUNWAYML_API_SECRET")
            self._client = AsyncRunwayML(api_key=self.settings.runwayml_api_secret)
        return self._client

    async def start(self, request: VideoRequest) -> VideoJob:
        model = self.resolve_model(request.model)
        kwargs = {
            "model": model,
            "prompt_text": request.prompt,
            "ratio": RATIOS[request.aspect_ratio],
            "duration": request.duration_seconds,
        }
        try:
            if request.image_url:
                task = await self.client.image_to_video.create(prompt_image=request.image_url, **kwargs)
            else:
                task = await self.client.text_to_video.create(**kwargs)
        except runwayml.APIError as exc:
            raise ProviderError(self.name, str(exc)) from exc
        return VideoJob(provider=self.name, model=model, job_id=task.id, status="pending")

    async def status(self, job_id: str, model: str) -> VideoJob:
        try:
            task = await self.client.tasks.retrieve(job_id)
        except runwayml.APIError as exc:
            raise ProviderError(self.name, str(exc)) from exc

        status = STATUS.get(task.status, "running")
        job = VideoJob(provider=self.name, model=model, job_id=job_id, status=status)
        if task.status == "SUCCEEDED":
            job.video_url = task.output[0] if task.output else None
        elif task.status == "FAILED":
            job.error = getattr(task, "failure", "failed")
        elif task.status == "CANCELLED":
            job.error = "cancelled"
        return job
