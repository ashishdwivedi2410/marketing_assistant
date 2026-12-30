"""Everything an agent may use besides an AI model: backend integrations, media
files, ffmpeg, publishing, and small helpers (JSON parsing, prompt templates).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

import httpx

MEDIA_DIR = Path(os.environ.get("AI_AGENTS_MEDIA_DIR", Path(tempfile.gettempdir()) / "marketing-driver-media"))
EXTENSIONS = {"video/mp4": ".mp4", "audio/mpeg": ".mp3", "image/png": ".png", "image/jpeg": ".jpg",
              "image/webp": ".webp", "text/plain": ".txt"}


class ToolError(Exception):
    pass


class Tools:
    """One per pipeline run. `services` is the backend's services object (None in unit tests)."""

    def __init__(self, services: Any = None, workspace_id: str | None = None, job_id: str | None = None,
                 media_dir: Path | None = None):
        self.services = services
        self.workspace_id = workspace_id or "local"
        self.job_id = job_id or "job"
        self.media_dir = Path(media_dir or MEDIA_DIR)
        self._http: httpx.AsyncClient | None = None

    @property
    def http(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(timeout=300, follow_redirects=True)
        return self._http

    # --- backend integrations --------------------------------------------

    @property
    def cache(self) -> Any:
        """The backend's cache (Redis in production), or None when running without the backend."""
        return getattr(self.services, "cache", None) if self.services is not None else None

    def integration(self, name: str) -> Any:
        if self.services is None:
            raise ToolError("Integrations need the backend (run the pipeline from the backend worker)")
        return self.services.integrations.get(name)

    async def token(self, name: str) -> Any | None:
        """The workspace's login for a platform, or None if it isn't connected."""
        from app.integrations.base import IntegrationError
        from app.services import integration_service

        try:
            return await integration_service.get_token(self.services, self.workspace_id, name)
        except IntegrationError:
            return None

    async def credentials(self, name: str) -> dict[str, str] | None:
        from app.integrations.base import IntegrationError
        from app.services import integration_service

        try:
            return await integration_service.get_credentials(self.services, self.workspace_id, name)
        except IntegrationError:
            return None

    async def performance_history(self) -> list[dict[str, Any]]:
        if self.services is None:
            return []
        return await self.services.store.list_metrics(self.workspace_id)

    async def publish(self, job: dict[str, Any], platforms: list[str]) -> tuple[dict[str, Any], dict[str, str]]:
        from app.workers.jobs import publish_job

        return await publish_job(self.services, job, platforms)

    # --- media files -------------------------------------------------------

    def _storage(self) -> Any | None:
        if self.services is None:
            return None
        storage = self.services.integrations.get("storage.s3")
        return storage if storage.is_configured() else None

    async def save_media(self, name: str, data: bytes, content_type: str) -> dict[str, Any]:
        """Saves a file to S3 if it's set up, otherwise to a local folder. Returns an asset dict for the state."""
        storage = self._storage()
        if storage:
            key = f"{self.workspace_id}/{self.job_id}/{name}"
            await storage.upload_bytes(key, data, content_type)
            return {"storage_key": key, "content_type": content_type}
        path = self.media_dir / self.workspace_id / self.job_id / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return {"local_path": str(path), "content_type": content_type}

    async def read_media(self, asset: dict[str, Any]) -> bytes:
        if asset.get("local_path"):
            return Path(asset["local_path"]).read_bytes()
        if asset.get("storage_key"):
            storage = self._storage()
            if storage is None:
                raise ToolError("File is in storage but S3 is not configured")
            return await storage.download_bytes(asset["storage_key"])
        url = asset.get("url") or asset.get("video_url")
        if url:
            return await self.download(url)
        raise ToolError(f"Can't read media asset: {asset}")

    @staticmethod
    def audio_name(asset: dict[str, Any] | None, stem: str = "voice") -> str:
        """A file name with the right extension for an audio asset (the voice can be MP3 or WAV)."""
        return f"{stem}.wav" if "wav" in ((asset or {}).get("content_type") or "") else f"{stem}.mp3"

    async def media_file(self, asset: dict[str, Any], workdir: Path, name: str) -> Path:
        """A local file path for an asset (ffmpeg needs files)."""
        if asset.get("local_path"):
            return Path(asset["local_path"])
        path = workdir / name
        path.write_bytes(await self.read_media(asset))
        return path

    async def public_url(self, asset: dict[str, Any] | None) -> str | None:
        if not asset:
            return None
        if asset.get("storage_key") and self._storage():
            return await self._storage().presigned_url(asset["storage_key"], expires_seconds=6 * 3600)
        return asset.get("url") or asset.get("video_url")

    async def download(self, url: str) -> bytes:
        response = await self.http.get(url)
        if response.is_error:
            raise ToolError(f"Download failed ({response.status_code}): {url}")
        return response.content

    def workdir(self, label: str) -> Path:
        path = Path(tempfile.mkdtemp(prefix=f"{label}_"))
        return path


# --- ffmpeg ----------------------------------------------------------------


def ffmpeg_exe() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise ToolError("ffmpeg not found: install ffmpeg (or `pip install imageio-ffmpeg`)") from exc


async def run_ffmpeg(args: list[str], *, cwd: Path | None = None, timeout: float = 900) -> None:
    process = await asyncio.create_subprocess_exec(
        ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error", *[str(a) for a in args],
        cwd=str(cwd) if cwd else None, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        _, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
    except asyncio.TimeoutError as exc:
        process.kill()
        raise ToolError("ffmpeg timed out") from exc
    if process.returncode != 0:
        raise ToolError(f"ffmpeg failed: {stderr.decode(errors='replace')[-800:]}")


async def media_duration(path: Path) -> float:
    """Length in seconds, read from ffmpeg's output (works without ffprobe)."""
    process = await asyncio.create_subprocess_exec(
        ffmpeg_exe(), "-hide_banner", "-i", str(path), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    _, stderr = await process.communicate()
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", stderr.decode(errors="replace"))
    if not match:
        raise ToolError(f"Couldn't read the length of {path.name}")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


# --- text helpers ------------------------------------------------------------


def extract_json(text: str) -> Any:
    """Parses JSON from a model reply, ignoring ``` fences and any words around it."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    starts = [i for i in (cleaned.find("{"), cleaned.find("[")) if i != -1]
    if not starts:
        raise ValueError("no JSON found in the reply")
    start = min(starts)
    end = max(cleaned.rfind("}"), cleaned.rfind("]"))
    try:
        return json.loads(cleaned[start:end + 1])
    except json.JSONDecodeError as exc:
        raise ValueError(f"reply is not valid JSON: {exc}") from exc


def render(template: str, values: dict[str, Any]) -> str:
    """Fills {{name}} placeholders. Lists and dicts are inserted as JSON."""
    def replace(match: re.Match) -> str:
        value = values.get(match.group(1))
        if value is None:
            return "(none)"
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False, indent=1)
        return str(value)

    return re.sub(r"\{\{(\w+)\}\}", replace, template)


def extension_for(content_type: str) -> str:
    return EXTENSIONS.get(content_type, "")


# --- video settings and subtitles (ASS format, burned in with ffmpeg) -------------

WIDTH, HEIGHT, FPS = 1080, 1920, 30
FIT_VERTICAL = f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT},fps={FPS},setsar=1"
ENCODE = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]


def ass_time(seconds: float) -> str:
    centis = int(round(max(seconds, 0) * 100))
    hours, rest = divmod(centis, 360000)
    minutes, rest = divmod(rest, 6000)
    secs, cs = divmod(rest, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def ass_text(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def build_ass(lines: list[tuple[float, float, str]], *, font: str = "Arial", size: int = 84,
              alignment: int = 2, margin_v: int = 420, colour: str = "&H00FFFFFF") -> str:
    """A subtitle file for a 1080x1920 video. alignment 2 = bottom centre, 8 = top centre."""
    header = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, "
        "MarginV, Encoding\n"
        f"Style: Main,{font},{size},{colour},&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,"
        f"{alignment},60,60,{margin_v},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events = "".join(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Main,,0,0,0,,{ass_text(t)}\n" for s, e, t in lines if e > s)
    return header + events
