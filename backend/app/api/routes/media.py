"""Links for previewing a job's media (video, cover, voiceover) in the browser.

A browser <video> tag can't send a login header, so the frontend first asks for
a short-lived link: an S3 presigned URL, or, for files saved locally during
development, a signed link to this server that expires after an hour.
"""

import mimetypes
import tempfile
import time
from pathlib import Path
from typing import Any

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.api.deps import current_user, get_services
from app.services import pipeline_service
from app.services.container import Services

router = APIRouter(tags=["media"])
LINK_SECONDS = 3600


def media_root(services: Services) -> Path:
    configured = services.settings.ai_agents_media_dir
    return Path(configured or Path(tempfile.gettempdir()) / "marketing-driver-media").resolve()


def pick_asset(state: dict[str, Any], key: str, index: int) -> dict[str, Any] | None:
    value = state.get(key)
    if isinstance(value, list):
        value = value[index] if 0 <= index < len(value) else None
    return value if isinstance(value, dict) else None


@router.get("/pipeline/jobs/{job_id}/media/{key}")
async def media_link(
    job_id: str, key: str, index: int = 0, services: Services = Depends(get_services), user: dict = Depends(current_user)
) -> dict[str, str]:
    job = await pipeline_service.get_job(services, user["workspace_id"], job_id)
    asset = pick_asset(job["state"], key, index)
    if not asset:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No {key} on this job yet")
    storage = services.integrations.get("storage.s3")
    if asset.get("storage_key") and storage.is_configured():
        return {"url": await storage.presigned_url(asset["storage_key"], expires_seconds=LINK_SECONDS)}
    if asset.get("local_path"):
        token = jwt.encode({"typ": "media", "path": asset["local_path"], "exp": int(time.time()) + LINK_SECONDS},
                           services.settings.jwt_secret, algorithm=services.settings.jwt_algorithm)
        base = f"{services.settings.public_base_url.rstrip('/')}{services.settings.api_prefix}"
        return {"url": f"{base}/media/local/{token}"}
    if asset.get("url") or asset.get("video_url"):
        return {"url": asset.get("url") or asset["video_url"]}
    raise HTTPException(status.HTTP_404_NOT_FOUND, f"{key} has no file to show")


@router.get("/media/local/{token}", include_in_schema=False)
async def local_file(token: str, services: Services = Depends(get_services)) -> FileResponse:
    try:
        payload = jwt.decode(token, services.settings.jwt_secret, algorithms=[services.settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Link expired or invalid") from exc
    path = Path(payload.get("path", "")).resolve()
    if payload.get("typ") != "media" or not path.is_relative_to(media_root(services)) or not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found")
    return FileResponse(path, media_type=mimetypes.guess_type(path.name)[0] or "application/octet-stream")
