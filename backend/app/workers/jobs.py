"""The background jobs. Each takes ctx (holding ctx["services"]) plus its arguments."""

from __future__ import annotations

import asyncio
import importlib
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from app.core.logging import get_logger
from app.integrations.base import PublishRequest
from app.services import integration_service
from app.services.pipeline_service import set_status
from app.workers.queue import enqueue

log = get_logger(__name__)
# Research worth keeping over time (database table research_snapshots).
RESEARCH_KEYS = ("trend_candidates", "reddit_insights", "youtube_insights", "keywords",
                 "competitor_posts", "competitor_x_posts", "competitor_outliers", "winning_formats")
BACKEND_DIR = Path(__file__).resolve().parents[2]


def load_orchestrator(ai_agents_path: str) -> Any | None:
    """Imports ai-agents/orchestrator/master_orchestrator.py, or None if it isn't there yet."""
    path = Path(ai_agents_path)
    if not path.is_absolute():
        path = (BACKEND_DIR / path).resolve()
    if not path.exists():
        return None
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
    try:
        return importlib.import_module("orchestrator.master_orchestrator")
    except ImportError:
        return None


async def run_pipeline_job(ctx: dict[str, Any], job_id: str) -> None:
    """Runs the next part of the 30-agent pipeline for one job.

    Contract with ai-agents: master_orchestrator.run_pipeline(job, services) returns
      {"status": <next job status>,
       "state": {<pipeline state updates>},
       "note": "<one line for the job history>",           (optional)
       "resume_at": <unix time to run the pipeline again>,  (optional, e.g. a scheduled post)
       "enqueue": [{"name": <job>, "at": <unix time>, "kwargs": {...}}]}  (optional, e.g. metric pulls)
    """
    services = ctx["services"]
    if not await services.store.get_job(job_id):
        return
    orchestrator = load_orchestrator(services.settings.ai_agents_path)
    if orchestrator is None:
        await set_status(services, job_id, "waiting_for_agents", "ai-agents is not installed yet")
        return
    job = await set_status(services, job_id, "running", "pipeline started")
    started = time.time()
    try:
        result = await orchestrator.run_pipeline(job, services)
    except Exception as exc:  # noqa: BLE001 - record any agent failure on the job
        log.exception("pipeline failed for %s", job_id)
        await set_status(services, job_id, "failed", str(exc))
        return
    status = result.get("status", "awaiting_approval")
    state = result.get("state", {})
    await set_status(services, job_id, status, result.get("note", "pipeline step finished"), state=state)
    await services.store.add_agent_runs(job_id, [e for e in state.get("agent_log", []) if e.get("at", 0) >= started])
    for kind in RESEARCH_KEYS:
        if state.get(kind) is not None:
            await services.store.add_research_snapshot(job["workspace_id"], job_id, kind, state[kind])
    if result.get("resume_at"):
        await enqueue(services, "run_pipeline_job", at=result["resume_at"], job_id=job_id)
    for follow_up in result.get("enqueue", []):
        await enqueue(services, follow_up["name"], at=follow_up.get("at"), **follow_up.get("kwargs", {}))


async def poll_video_job(
    ctx: dict[str, Any],
    job_id: str,
    provider: str,
    video_job_id: str,
    model: str,
    state_key: str,
    interval_seconds: float = 10,
    max_polls: int = 180,
) -> None:
    """Waits for a Runway/Veo video, copies it to storage, and saves it in the job state."""
    services = ctx["services"]
    video = None
    for _ in range(max_polls):
        video = await services.router.video_status(provider, video_job_id, model)
        if video.done:
            break
        await asyncio.sleep(interval_seconds)

    if not video or not video.done:
        value: dict[str, Any] = {"error": "video generation timed out", "provider": provider, "job_id": video_job_id}
    elif video.status == "failed":
        value = {"error": video.error, "provider": provider, "job_id": video_job_id}
    else:
        value = {"provider": provider, "model": model}
        storage = services.integrations.get("storage.s3")
        if storage.is_configured() and video.video_url:
            job = await services.store.get_job(job_id)
            data = await services.providers.video(provider).download(video.video_url)
            key = f"{job['workspace_id']}/{job_id}/{state_key}.mp4"
            value["storage_key"] = await storage.upload_bytes(key, data, "video/mp4")
        else:
            value["video_url"] = video.video_url  # provider link: expires, so set up storage
    await services.store.update_job(job_id, state={state_key: value})


async def _public_url(services: Any, asset: dict[str, Any] | None) -> str | None:
    if not asset:
        return None
    if asset.get("storage_key"):
        return await services.integrations.get("storage.s3").presigned_url(asset["storage_key"], expires_seconds=6 * 3600)
    return asset.get("video_url") or asset.get("url")


class NoFinalVideo(Exception):
    pass


async def publish_job(services: Any, job: dict[str, Any], platforms: list[str] | None = None) -> tuple[dict[str, Any], dict[str, str]]:
    """Posts the job's final video to each platform. Returns (posted, errors).

    Shared by the publish_post job and the Uploader agent. Doesn't change the job status.
    """
    state = job["state"]
    video_url = await _public_url(services, state.get("final_video"))
    if not video_url:
        raise NoFinalVideo("no final video in the job state (local files can't be posted: set up S3)")
    covers = state.get("cover_options") or []
    request = PublishRequest(
        video_url=video_url,
        caption=state.get("post_caption", ""),
        title=state.get("post_title") or job.get("topic") or "",
        tags=state.get("hashtags", []),
        cover_url=await _public_url(services, covers[0]) if covers else None,
    )

    posted: dict[str, Any] = {}
    errors: dict[str, str] = {}
    for platform in platforms if platforms is not None else job["platforms"]:
        try:
            token = await integration_service.get_token(services, job["workspace_id"], platform)
            result = await services.integrations.get(platform).publish(token, request)
            posted[platform] = asdict(result)
        except Exception as exc:  # noqa: BLE001 - one platform failing shouldn't stop the others
            log.warning("publish to %s failed for %s: %s", platform, job["id"], exc)
            errors[platform] = str(exc)
    return posted, errors


async def publish_post(ctx: dict[str, Any], job_id: str) -> None:
    """Manual publish: uploads the job's video to every platform on the job right now."""
    services = ctx["services"]
    job = await set_status(services, job_id, "publishing", "uploading to platforms")
    try:
        posted, errors = await publish_job(services, job)
    except NoFinalVideo:
        await set_status(services, job_id, "failed", "no final video in the job state")
        return

    status = "published" if posted else "failed"
    note = f"posted to {', '.join(posted) or 'no platforms'}" + (f"; failed: {', '.join(errors)}" if errors else "")
    await set_status(services, job_id, status, note, state={"post_ids": posted, "publish_errors": errors})


async def pull_post_metrics(ctx: dict[str, Any], job_id: str) -> None:
    """Reads views/likes/comments for each published post (the Analytics agent runs this at 1h, 24h, 7d)."""
    services = ctx["services"]
    job = await services.store.get_job(job_id)
    if not job:
        return
    for platform, post in (job["state"].get("post_ids") or {}).items():
        try:
            token = await integration_service.get_token(services, job["workspace_id"], platform)
            metrics = await services.integrations.get(platform).metrics(token, post["post_id"])
        except Exception as exc:  # noqa: BLE001
            log.warning("metrics from %s failed for %s: %s", platform, job_id, exc)
            continue
        await services.store.add_metrics(
            {"workspace_id": job["workspace_id"], "job_id": job_id, "platform": platform,
             "post_id": post["post_id"], "posted_at": post.get("posted_at"), "metrics": metrics, "at": time.time()}
        )


JOBS = {
    "run_pipeline_job": run_pipeline_job,
    "poll_video_job": poll_video_job,
    "publish_post": publish_post,
    "pull_post_metrics": pull_post_metrics,
}
