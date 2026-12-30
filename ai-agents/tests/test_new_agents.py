"""Agents wired to Grok, Kling, HeyGen, Sync and the OpenAI backup voice (with fakes)."""

import hashlib
import io
import wave
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fakes import FakeLLM


def iso(hours_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).isoformat()


def silence(seconds: float = 1.0) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(24000)
        out.writeframes(b"\x00\x00" * int(24000 * seconds))
    return buffer.getvalue()


class FakeAvatar:
    def __init__(self, configured=True, default_avatar_id="av-default"):
        self.configured, self.default_avatar_id = configured, default_avatar_id
        self.uploads, self.created = [], []

    def is_configured(self):
        return self.configured

    async def upload_audio(self, data, *, filename, content_type):
        self.uploads.append((filename, content_type, len(data)))
        return "asset-1"

    async def create_video(self, **kwargs):
        self.created.append(kwargs)
        return "hg-1"

    async def status(self, video_id):
        return {"status": "succeeded", "video_url": "https://heygen.test/hg-1.mp4", "error": None}


class FakeLipSync:
    def __init__(self, configured=True, result=b"SYNCED", error=None):
        self.configured, self.result, self.error, self.calls = configured, result, error, []

    def is_configured(self):
        return self.configured

    async def sync(self, *, video_url, audio_url):
        self.calls.append((video_url, audio_url))
        if self.error:
            raise self.error
        return self.result


# --- Trends and 24h Watch use Grok -----------------------------------------------


def test_trends_and_watch_default_to_grok(agents):
    assert agents["trends_agent"].model_choice()["provider"] == "grok"
    assert agents["trends_agent"].model_choice()["fallback"] == "perplexity"
    assert agents["watch_24h_agent"].model_choice() == {"provider": "grok", "fallback": None, "model": None, "temperature": None}
    assert agents["broll_agent"].model_choice()["provider"] == "kling"


async def test_watch_reads_competitors_x_posts_with_grok(agents, make_ctx):
    llm = FakeLLM({"watch_24h_agent": {"summary": "Both push 10-minute routines.", "posts": [
        {"account": "@RivalFit", "text": "New 10 min abs", "url": "https://x.com/RivalFit/status/1", "posted_at": iso(3), "views": "12000", "likes": 300},
        {"account": "stranger", "text": "not a competitor", "url": "https://x.com/stranger/status/2", "posted_at": iso(1)},
        {"account": "rivalfit", "text": "too old", "url": "https://x.com/rivalfit/status/3", "posted_at": iso(40)},
        {"account": "gymco", "text": "no link"},
    ]}}, citations=["https://x.com/RivalFit/status/1"])
    ctx = make_ctx({"competitor_posts": {"posts": [{"id": "d", "views": 500, "published_at": iso(2)}]},
                    "competitor_accounts": {"youtube": ["UC1"], "x": ["@rivalfit", "gymco", "rivalfit"]}}, llm=llm)

    updates = await agents["watch_24h_agent"].execute(ctx)

    assert [v["id"] for v in updates["competitor_velocity"]] == ["d"]  # YouTube numbers still there
    x = updates["competitor_x_posts"]
    assert [p["text"] for p in x["posts"]] == ["New 10 min abs"] and x["posts"][0]["views"] == 12000
    assert x["summary"] == "Both push 10-minute routines." and x["handles"] == ["rivalfit", "gymco"]
    search = llm.calls[0]["search"]["x"]
    assert search["allowed_x_handles"] == ["rivalfit", "gymco"]
    assert search["from_date"] == (datetime.now(timezone.utc) - timedelta(hours=24)).date().isoformat()


async def test_watch_skips_x_without_handles_and_survives_grok_errors(agents, make_ctx):
    llm = FakeLLM()
    updates = await agents["watch_24h_agent"].execute(make_ctx({"competitor_posts": {"posts": []}}, llm=llm))
    assert updates["competitor_x_posts"] == {"posts": [], "handles": []} and not llm.calls

    class BrokenLLM(FakeLLM):
        async def text(self, *args, **kwargs):
            raise RuntimeError("Agent 'watch_24h_agent': every provider failed: grok: no API key set")

    ctx = make_ctx({"competitor_posts": {"posts": [{"id": "d", "views": 50, "published_at": iso(1)}]},
                    "competitor_accounts": {"x": ["rival"]}}, llm=BrokenLLM())
    updates = await agents["watch_24h_agent"].execute(ctx)
    assert len(updates["competitor_velocity"]) == 1
    assert "no API key" in updates["competitor_x_posts"]["error"]


# --- Voice -------------------------------------------------------------------------


async def test_voice_saves_the_backup_voice_as_wav_with_a_fingerprint(agents, make_ctx):
    audio = silence(1.0)

    class FakeVoice:
        async def speak(self, text, *, voice_id=None):
            return SimpleNamespace(audio=audio, content_type="audio/wav", extension="wav", provider="openai")

    ctx = make_ctx({"script_final": {"full_text": "Ten minutes a day."}}, integrations={"media.voice": FakeVoice()})
    track = (await agents["voice_agent"].execute(ctx))["voice_track"]

    assert track["local_path"].endswith("voice.wav") and track["content_type"] == "audio/wav"
    assert track["provider"] == "openai" and track["sha1"] == hashlib.sha1(audio).hexdigest()
    assert track["seconds"] == pytest.approx(1.0, abs=0.05)
    assert ctx.tools.audio_name(track) == "voice.wav"


# --- AI Avatar and Lip Sync ------------------------------------------------------------


async def test_avatar_uploads_the_voice_to_heygen_without_s3(agents, make_ctx, tmp_path):
    voice_file = tmp_path / "voice.wav"
    voice_file.write_bytes(silence(0.5))
    heygen = FakeAvatar()
    ctx = make_ctx({"voice_track": {"local_path": str(voice_file), "content_type": "audio/wav", "sha1": "s1"},
                    "brand_profile": {"avatar_id": "av-brand"}, "scene_plan": {"scenes": []}},
                   integrations={"media.avatar": heygen, "media.lipsync": FakeLipSync(configured=False)},
                   job={"id": "job1", "topic": "abs"})

    clip = (await agents["ai_avatar_agent"].execute(ctx))["avatar_clip"]

    assert heygen.uploads == [("voice.wav", "audio/wav", voice_file.stat().st_size)]
    assert heygen.created == [{"avatar_id": "av-brand", "audio_asset_id": "asset-1", "title": "marketing-driver: abs"}]
    assert (clip["source"], clip["voice_sha1"], clip["heygen_video_id"]) == ("heygen", "s1", "hg-1")


async def test_avatar_uses_presenter_footage_or_reuses_last_clip_when_sync_can_fix_lips(agents, make_ctx):
    voice = {"url": "https://s3.test/voice.mp3", "sha1": "new"}
    heygen = FakeAvatar()
    integrations = {"media.avatar": heygen, "media.lipsync": FakeLipSync()}

    footage = make_ctx({"voice_track": voice, "brand_profile": {"presenter_video_url": "https://cdn.test/me.mp4"}}, integrations=integrations)
    clip = (await agents["ai_avatar_agent"].execute(footage))["avatar_clip"]
    assert (clip["source"], clip["url"]) == ("presenter", "https://cdn.test/me.mp4")

    old = {"url": "https://s3.test/avatar.mp4", "source": "heygen", "voice_sha1": "old"}
    fix = make_ctx({"voice_track": voice, "avatar_clip": old}, integrations=integrations)
    assert (await agents["ai_avatar_agent"].execute(fix))["avatar_clip"] == old
    assert not heygen.created  # no new render


async def test_avatar_skips_without_heygen(agents, make_ctx):
    ctx = make_ctx({"voice_track": {"url": "https://s3.test/v.mp3"}},
                   integrations={"media.avatar": FakeAvatar(configured=False), "media.lipsync": FakeLipSync(configured=False)})
    updates = await agents["ai_avatar_agent"].execute(ctx)
    assert updates["avatar_clip"] is None


async def test_lip_sync_passes_matching_clips_and_syncs_the_rest(agents, make_ctx):
    voice = {"url": "https://s3.test/voice.mp3", "sha1": "v2"}
    lipsync = FakeLipSync()

    matching = {"url": "https://s3.test/avatar.mp4", "source": "heygen", "voice_sha1": "v2"}
    updates = await agents["lip_sync_agent"].execute(make_ctx({"avatar_clip": matching, "voice_track": voice},
                                                              integrations={"media.lipsync": lipsync}))
    assert updates["synced_clip"] == matching and not lipsync.calls

    reused = {**matching, "voice_sha1": "v1"}
    synced = (await agents["lip_sync_agent"].execute(make_ctx({"avatar_clip": reused, "voice_track": voice},
                                                              integrations={"media.lipsync": lipsync})))["synced_clip"]
    assert lipsync.calls == [("https://s3.test/avatar.mp4", "https://s3.test/voice.mp3")]
    assert synced["source"] == "heygen+sync" and synced["voice_sha1"] == "v2" and synced["local_path"].endswith("synced.mp4")


async def test_lip_sync_failure_passes_the_clip_through(agents, make_ctx):
    from app.integrations.base import IntegrationError

    clip = {"url": "https://cdn.test/me.mp4", "source": "presenter", "voice_sha1": None}
    lipsync = FakeLipSync(error=IntegrationError("Sync rejected the lip sync: no face"))
    ctx = make_ctx({"avatar_clip": clip, "voice_track": {"url": "https://s3.test/v.mp3", "sha1": "v"}},
                   integrations={"media.lipsync": lipsync})
    updates = await agents["lip_sync_agent"].execute(ctx)
    assert updates["synced_clip"] == clip


# --- Research answers come from the cache the second time -------------------------------


async def test_trends_reuses_its_answer_for_the_same_inputs(agents, make_ctx):
    from app.services.cache import MemoryCache

    cache = MemoryCache()
    llm = FakeLLM({"trends_agent": {"topics": [{"topic": "desk stretches", "trend_score": 8}]}}, citations=["https://x.com/a/status/1"])
    for _ in range(2):
        ctx = make_ctx({"niche": "fitness", "region": "IN"}, llm=llm)
        ctx.tools.services = SimpleNamespace(cache=cache)
        updates = await agents["trends_agent"].execute(ctx)
        assert updates["trend_candidates"]["topics"][0]["topic"] == "desk stretches"
        assert updates["trend_candidates"]["sources"] == ["https://x.com/a/status/1"]
    assert len(llm.calls) == 1  # the second run was free

    other = make_ctx({"niche": "cooking", "region": "IN"}, llm=llm)
    other.tools.services = SimpleNamespace(cache=cache)
    llm.replies["trends_agent"] = {"topics": []}
    await agents["trends_agent"].execute(other)
    assert len(llm.calls) == 2  # different inputs ask again
