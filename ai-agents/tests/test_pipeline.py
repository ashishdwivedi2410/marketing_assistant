"""End to end: the backend worker runs the real orchestrator and all 30 agents.

Models, voice, stock footage, storage and the platform are faked; ffmpeg is
real, so this builds an actual 1080x1920 video. Flow:
  create -> awaiting_approval, then request changes -> only the Cover re-runs,
  then approve -> posted, with 3 metric pulls scheduled.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import respx
from app.core.config import Settings
from app.integrations.base import PublishResult
from app.llm.base import ImageProvider, ImageResult, TextProvider, TextResult, Usage
from app.services import integration_service
from app.services.container import build_services
from app.workers import jobs

from core.registry import ROOT
from core.tools import media_duration

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")

SCRIPT = "You don't need a gym. Do squats for one minute. Then push-ups. Then a plank. Repeat three times. Follow for more."
SCRIPTED = {
    "Trends": {"topics": [{"topic": "10-minute home workouts", "why": "new year", "trend_score": 8, "sources": ["https://ex.com"]}]},
    "Keywords": {"topics": [{"topic": "10-minute home workouts", "keywords": ["home workout"], "hashtags": ["homeworkout"]}]},
    "Ranker": {"ranked": [{"topic": "10-minute home workouts", "score": 9, "reason": "rising", "angle": "no equipment"}]},
    "Format": {"length_seconds": 20, "hook_type": "question", "structure": ["hook", "moves", "cta"], "visual_style": "fast cuts"},
    "Style": {"voice": ["upbeat"], "do": ["short sentences"], "dont": ["jargon"], "example_lines": ["Let's go."]},
    "Writer": {"title": "3 moves, 10 minutes, no gym", "script": SCRIPT, "caption": "Try it tonight?", "hashtags": ["#fitness"]},
    "Hooks": {"hooks": [{"hook": "No gym? No problem.", "type": "claim"}, {"hook": "Got ten minutes?", "type": "question"},
                        {"hook": "This beats the gym.", "type": "claim"}]},
    "Scorer": {"score": 8.5, "feedback": [], "best_hook_index": 1},
    "Fact Check": {"claims": [], "revised_script": SCRIPT},
    "Scenes": {"scenes": [
        {"voiceover": "Got ten minutes? You don't need a gym.", "shot": "avatar", "broll_query": "person at home", "on_screen_text": "10 MIN"},
        {"voiceover": "Do squats for one minute. Then push-ups.", "shot": "broll", "broll_query": "squats in a living room"},
        {"voiceover": "Then a plank. Repeat three times.", "shot": "text", "on_screen_text": "3 ROUNDS"},
        {"voiceover": "Follow for more.", "shot": "broll", "broll_query": "phone follow button"},
    ]},
    "Fixes": {"rerun": ["cover_agent"], "instructions": {"cover_agent": "brighter colours"}, "summary": "brighter cover"},
}


class ScriptedText(TextProvider):
    """Replies with the JSON for whichever agent's prompt it receives ("You are the X agent")."""

    def __init__(self, settings, name):
        super().__init__(settings)
        self.name, self.display_name = name, name

    def is_configured(self):
        return True

    @property
    def default_model(self):
        return "scripted"

    async def generate(self, request):
        agent = re.search(r"You are the (.+?) agent", request.system or "").group(1)
        return TextResult(json.dumps(SCRIPTED[agent]), self.name, "scripted", Usage(1, 1))


class FakeImage(ImageProvider):
    name = display_name = "gpt-image"

    def is_configured(self):
        return True

    @property
    def default_model(self):
        return "fake"

    async def generate(self, request):
        return ImageResult([b"\x89PNG cover"], "image/png", self.name, "fake")


class MemoryS3:
    name, display_name, implemented = "storage.s3", "S3", True

    def __init__(self):
        self.files = {}

    def is_configured(self):
        return True

    async def upload_bytes(self, key, data, content_type):
        self.files[key] = data
        return key

    async def download_bytes(self, key):
        return self.files[key]

    async def presigned_url(self, key, expires_seconds=3600):
        return f"https://s3.test/{key}"


class FakeVoice:
    name, display_name, implemented = "media.voice", "Voice", True

    def __init__(self, mp3: bytes):
        self.mp3 = mp3

    def is_configured(self):
        return True

    async def synthesize(self, text, voice_id=None, model=None):
        return self.mp3


class FakeStock:
    name, display_name, implemented = "media.stock_footage", "Stock", True

    def is_configured(self):
        return True

    async def search(self, query, orientation="portrait", per_page=10):
        return [{"video_url": "https://stock.test/clip.mp4", "duration": 10, "credit": "Test", "page_url": "https://stock.test"}]


class FakeYouTube:
    name, display_name, implemented, auth = "social.youtube", "YouTube", True, "oauth2"

    def __init__(self):
        self.requests = []

    def is_configured(self):
        return True

    async def refresh(self, token):
        return token

    async def search_videos(self, *args, **kwargs):
        from app.integrations.base import IntegrationError

        raise IntegrationError("YouTube search needs GOOGLE_API_KEY or a connected account")

    async def publish(self, token, request):
        self.requests.append(request)
        return PublishResult(platform="youtube", post_id="yt123", url="https://youtube.com/watch?v=yt123")


def ffmpeg(*args, out: Path) -> bytes:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args, str(out)], check=True)
    return out.read_bytes()


@pytest.fixture(scope="module")
def media(tmp_path_factory):
    folder = tmp_path_factory.mktemp("fixtures")
    return {
        "voice": ffmpeg("-f", "lavfi", "-i", "sine=frequency=330:duration=6", "-c:a", "libmp3lame", out=folder / "voice.mp3"),
        "clip": ffmpeg("-f", "lavfi", "-i", "testsrc=size=720x1280:rate=30:duration=4", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                       out=folder / "clip.mp4"),
    }


@pytest.fixture
def services(media, monkeypatch, tmp_path):
    monkeypatch.setenv("AI_AGENTS_MEDIA_DIR", str(tmp_path / "media"))
    settings = Settings(_env_file=None, jwt_secret="x" * 40, ai_agents_path=str(ROOT))
    services = build_services(settings)
    for name in ("gpt", "claude", "gemini", "perplexity"):
        services.providers.register("text", name, ScriptedText(settings, name))
    services.providers.register("image", "gpt-image", FakeImage(settings))
    services.integrations.set("storage.s3", MemoryS3())
    services.integrations.set("media.voice", FakeVoice(media["voice"]))
    services.integrations.set("media.stock_footage", FakeStock())
    services.integrations.set("social.youtube", FakeYouTube())
    return services


async def run(services):
    await jobs.run_pipeline_job({"services": services}, "job_1")
    return await services.store.get_job("job_1")


@respx.mock
async def test_full_pipeline_create_fix_publish(services, media, monkeypatch, tmp_path):
    respx.get("https://stock.test/clip.mp4").respond(content=media["clip"])
    scheduled = []

    async def record_enqueue(_services, name, *, at=None, **kwargs):
        scheduled.append({"name": name, "at": at, **kwargs})

    monkeypatch.setattr(jobs, "enqueue", record_enqueue)
    await services.store.create_job({
        "id": "job_1", "workspace_id": "ws1", "topic": None, "platforms": ["youtube"], "status": "queued",
        "state": {"niche": "home fitness", "timezone": "Asia/Kolkata", "brand_profile": {"post_immediately": True}},
        "history": [], "created_at": 0, "updated_at": 0,
    })

    # 1. create: research -> script -> video -> edit -> review
    job = await run(services)
    assert job["status"] == "awaiting_approval", job["history"][-1]
    state = job["state"]
    s3 = services.integrations.get("storage.s3")
    final = tmp_path / "final.mp4"
    final.write_bytes(s3.files[state["final_video"]["storage_key"]])
    assert abs(await media_duration(final) - 6.0) < 0.5  # as long as the voiceover
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", str(final)], capture_output=True, text=True).stdout.strip()
    assert probe == "1080,1920"
    assert state["review_package"]["title"] == "3 moves, 10 minutes, no gym"
    assert state["script_final"]["hook"] == "Got ten minutes?"
    assert state["transcript"]["source"] == "estimated" and state["cover_options"]
    ran = [e["agent"] for e in state["agent_log"]]
    failed = [(e["agent"], e.get("error")) for e in state["agent_log"] if not e["ok"]]
    assert len(ran) == 27 and not failed, failed
    assert "fixes_agent" not in ran and "uploader_agent" not in ran

    # 2. the reviewer asks for a brighter cover: only Cover (+ Schedule, Desk) re-run
    await services.store.update_job("job_1", state={"approval_status": "changes_requested", "reviewer_notes": "Cover is too dark"})
    job = await run(services)
    assert job["status"] == "awaiting_approval"
    reran = [e["agent"] for e in job["state"]["agent_log"][len(ran):]]
    assert reran == ["fixes_agent", "cover_agent", "schedule_agent", "desk_agent"]

    # 3. approved: posted to YouTube (post_immediately), metric pulls scheduled
    await integration_service._save_token(services, "ws1", "social.youtube", __import__("app.integrations.base", fromlist=["OAuthToken"]).OAuthToken("tok"))
    await services.store.update_job("job_1", state={"approval_status": "approved"})
    job = await run(services)
    assert job["status"] == "published", job["history"][-1]
    assert job["state"]["post_ids"]["youtube"]["post_id"] == "yt123"
    youtube = services.integrations.get("social.youtube")
    assert youtube.requests[0].video_url.startswith("https://s3.test/ws1/job_1/final_video.mp4")
    assert [s["name"] for s in scheduled] == ["pull_post_metrics"] * 3

    # 4. running again never posts twice
    await run(services)
    assert len(youtube.requests) == 1


async def test_backend_reports_a_failed_agent(services, monkeypatch):
    monkeypatch.setattr(jobs, "enqueue", lambda *a, **k: None)
    services.integrations.set("media.voice", type("NoVoice", (FakeVoice,), {"synthesize": _fail})(b""))
    await services.store.create_job({
        "id": "job_1", "workspace_id": "ws1", "topic": "desk stretches", "platforms": ["youtube"], "status": "queued",
        "state": {}, "history": [], "created_at": 0, "updated_at": 0,
    })
    with respx.mock:
        respx.get("https://stock.test/clip.mp4").respond(content=b"")
        job = await run(services)
    assert job["status"] == "failed" and "voice_agent failed" in job["history"][-1]["note"]
    assert job["state"]["script_final"]  # work done before the failure is kept


async def _fail(*args, **kwargs):
    raise RuntimeError("ElevenLabs is down")
