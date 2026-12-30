"""Veo video generation from Google (google-genai SDK).

Two ways to connect:
  - Gemini API:  set GEMINI_API_KEY
  - Vertex AI:   set GOOGLE_CLOUD_PROJECT and GOOGLE_CLOUD_LOCATION (uses your Google Cloud login)
VEO_MODEL must be set to a Veo model your account can use. Google retires
preview models, so check the model list before you pick one (see README.md).
You can also reach Veo through Runway: set an agent's provider to "runway" and
its model to a Runway Veo model.
"""

from __future__ import annotations

import httpx
from google import genai
from google.genai import errors, types

from app.core.config import Settings
from app.llm.base import ProviderError, ProviderNotConfigured, VideoJob, VideoProvider, VideoRequest


class VeoProvider(VideoProvider):
    name = "veo"
    display_name = "Veo (Google)"

    def __init__(self, settings: Settings, client: genai.Client | None = None):
        super().__init__(settings)
        self._client = client

    @property
    def uses_vertex(self) -> bool:
        return bool(self.settings.google_cloud_project)

    def is_configured(self) -> bool:
        has_auth = self._client is not None or self.uses_vertex or bool(self.settings.gemini_api_key)
        return has_auth and bool(self.settings.veo_model)

    @property
    def default_model(self) -> str:
        return self.settings.veo_model

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            if self.uses_vertex:
                self._client = genai.Client(
                    vertexai=True,
                    project=self.settings.google_cloud_project,
                    location=self.settings.google_cloud_location,
                )
            elif self.settings.gemini_api_key:
                self._client = genai.Client(api_key=self.settings.gemini_api_key)
            else:
                raise ProviderNotConfigured(self.name, "GEMINI_API_KEY or GOOGLE_CLOUD_PROJECT")
        return self._client

    async def start(self, request: VideoRequest) -> VideoJob:
        model = self.resolve_model(request.model)
        if not model:
            raise ProviderNotConfigured(self.name, "VEO_MODEL")
        config = types.GenerateVideosConfig(
            aspect_ratio=request.aspect_ratio,
            duration_seconds=request.duration_seconds,
            number_of_videos=1,
        )
        image = await self._load_image(request.image_url) if request.image_url else None
        try:
            operation = await self.client.aio.models.generate_videos(
                model=model, prompt=request.prompt, image=image, config=config
            )
        except errors.APIError as exc:
            raise ProviderError(self.name, str(exc)) from exc
        return VideoJob(provider=self.name, model=model, job_id=operation.name or "", status="running")

    async def status(self, job_id: str, model: str) -> VideoJob:
        try:
            operation = await self.client.aio.operations.get(types.GenerateVideosOperation(name=job_id))
        except errors.APIError as exc:
            raise ProviderError(self.name, str(exc)) from exc

        job = VideoJob(provider=self.name, model=model, job_id=job_id, status="running")
        if not operation.done:
            return job
        if operation.error:
            job.status, job.error = "failed", str(operation.error)
            return job
        videos = operation.response.generated_videos if operation.response else None
        if not videos or not videos[0].video or not videos[0].video.uri:
            job.status, job.error = "failed", "no video returned (it may have been filtered for safety)"
            return job
        job.status, job.video_url = "succeeded", videos[0].video.uri
        return job

    async def download(self, video_url: str) -> bytes:
        """Gemini API video links need the API key header to download."""
        headers = {} if self.uses_vertex else {"x-goog-api-key": self.settings.gemini_api_key}
        async with httpx.AsyncClient(follow_redirects=True, timeout=120) as http:
            response = await http.get(video_url, headers=headers)
            response.raise_for_status()
            return response.content

    async def _load_image(self, url: str) -> types.Image:
        if url.startswith("gs://"):
            return types.Image(gcs_uri=url)
        async with httpx.AsyncClient(follow_redirects=True, timeout=60) as http:
            response = await http.get(url)
            response.raise_for_status()
        mime = response.headers.get("content-type", "image/png").split(";")[0]
        return types.Image(image_bytes=response.content, mime_type=mime)
