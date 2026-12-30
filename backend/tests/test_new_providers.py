"""Grok, Kling, HeyGen, Sync, and the OpenAI backup voice, against mocked APIs."""

import io
import json
import wave
from types import SimpleNamespace

import httpx
import openai
import pytest
import respx
from app.integrations.base import IntegrationError, NotConfigured
from app.integrations.media.avatar import Avatar
from app.integrations.media.lipsync import LipSync
from app.integrations.media.voice import Voice
from app.llm.base import ProviderError, ProviderNotConfigured, TextRequest, VideoRequest
from app.llm.providers.text.grok import GrokProvider, search_tools
from app.llm.providers.video.kling import KlingProvider

from tests.test_text_providers import Recorder, openai_reply

KLING = "https://api-singapore.klingai.com"


# --- Grok ----------------------------------------------------------------


def grok(settings, *replies):
    create = Recorder(*replies)
    return GrokProvider(settings, client=SimpleNamespace(responses=SimpleNamespace(create=create))), create


async def test_grok_searches_x_and_web_by_default_and_returns_sources(settings):
    provider, create = grok(settings, openai_reply("rising", "grok-4.7", urls=["https://x.com/a/status/1", "https://news.test/b"]))

    result = await provider.generate(TextRequest.from_prompt("what's rising?", system="Be brief."))

    sent = create.calls[0]
    assert sent["model"] == "grok-4.7"
    assert sent["input"][0] == {"role": "system", "content": "Be brief."}
    assert sent["tools"] == [{"type": "x_search"}, {"type": "web_search"}]
    assert "temperature" not in sent
    assert (result.provider, result.text) == ("grok", "rising")
    assert result.citations == ["https://x.com/a/status/1", "https://news.test/b"]


async def test_grok_limits_x_search_to_given_handles(settings):
    provider, create = grok(settings, openai_reply())

    await provider.generate(TextRequest.from_prompt("q", search={"x": {"allowed_x_handles": ["@rival", "other"], "from_date": "2026-12-29"}}))

    assert create.calls[0]["tools"] == [{"type": "x_search", "allowed_x_handles": ["rival", "other"], "from_date": "2026-12-29"}]


async def test_grok_without_search(settings):
    provider, create = grok(settings, openai_reply())
    await provider.generate(TextRequest.from_prompt("write a hook", search={}))
    assert "tools" not in create.calls[0]


def test_search_tools_options():
    tools = search_tools({"x": {"allowed_x_handles": ["a"], "excluded_x_handles": ["b"]},
                          "web": {"allowed_domains": list("abcdefg"), "excluded_domains": ["z"]}}, "x,web")
    assert tools[0] == {"type": "x_search", "allowed_x_handles": ["a"]}  # xAI doesn't allow both lists
    assert tools[1] == {"type": "web_search", "filters": {"allowed_domains": list("abcde")}}
    assert search_tools(None, "") == []
    assert search_tools(None, "web") == [{"type": "web_search"}]


async def test_grok_errors_go_to_the_router(settings):
    error = openai.APIConnectionError(request=httpx.Request("POST", "https://api.grok.com/v1/responses"))
    provider, _ = grok(settings, error)
    with pytest.raises(ProviderError):
        await provider.generate(TextRequest.from_prompt("q"))
    assert not GrokProvider(settings).is_configured()
    with pytest.raises(ProviderNotConfigured):
        GrokProvider(settings).client  # noqa: B018


# --- Kling ---------------------------------------------------------------


def kling(settings):
    return KlingProvider(settings.model_copy(update={"kling_api_key": "kling-key"}))


@respx.mock
async def test_kling_text_to_video_portrait(settings):
    route = respx.post(f"{KLING}/text-to-video/kling-4.0").respond(
        json={"code": 0, "message": "ok", "data": {"id": "t1", "status": "submitted"}})

    job = await kling(settings).start(VideoRequest(prompt="sunrise over a gym", duration_seconds=6))

    sent = json.loads(route.calls.last.request.content)
    assert route.calls.last.request.headers["Authorization"] == "Bearer kling-key"
    assert sent["prompt"] == "sunrise over a gym"
    assert sent["settings"] == {"resolution": "1080p", "duration": 6, "aspect_ratio": "9:16"}
    assert (job.provider, job.job_id, job.status) == ("kling", "t1", "pending")


@respx.mock
async def test_kling_image_to_video_and_duration_limits(settings):
    route = respx.post(f"{KLING}/image-to-video/kling-4.0").respond(json={"code": 0, "data": {"id": "t2", "status": "submitted"}})

    await kling(settings).start(VideoRequest(prompt="zoom in", image_url="https://cdn.test/a.png", duration_seconds=1))

    sent = json.loads(route.calls.last.request.content)
    assert sent["contents"] == [{"type": "prompt", "text": "zoom in"}, {"type": "first_frame", "url": "https://cdn.test/a.png"}]
    assert sent["settings"]["duration"] == 3  # Kling's minimum


@respx.mock
async def test_kling_status(settings):
    respx.get(f"{KLING}/tasks", params={"task_ids": "t1"}).mock(side_effect=[
        httpx.Response(200, json={"code": 0, "data": [{"id": "t1", "status": "processing"}]}),
        httpx.Response(200, json={"code": 0, "data": [{"id": "t1", "status": "succeeded",
                                                         "outputs": [{"type": "video", "url": "https://cdn.kling/v.mp4"}]}]}),
        httpx.Response(200, json={"code": 0, "data": [{"id": "t1", "status": "failed", "message": "content risk control"}]}),
    ])
    provider = kling(settings)

    assert (await provider.status("t1", "kling-4.0")).status == "running"
    done = await provider.status("t1", "kling-4.0")
    assert (done.status, done.video_url) == ("succeeded", "https://cdn.kling/v.mp4")
    failed = await provider.status("t1", "kling-4.0")
    assert (failed.status, failed.error) == ("failed", "content risk control")


@respx.mock
async def test_kling_errors(settings):
    respx.post(f"{KLING}/text-to-video/kling-4.0").respond(429, json={"code": 1302, "message": "rate limited"})
    with pytest.raises(ProviderError, match="rate limited") as caught:
        await kling(settings).start(VideoRequest(prompt="x"))
    assert caught.value.retryable
    with pytest.raises(ProviderNotConfigured):
        await KlingProvider(settings).start(VideoRequest(prompt="x"))


# --- HeyGen --------------------------------------------------------------


def heygen(settings):
    return Avatar(settings.model_copy(update={"heygen_api_key": "hg-key", "heygen_avatar_id": "av1",
                                              "heygen_engine": "heygen-avatar-6"}))


@respx.mock
async def test_heygen_uploads_audio_and_renders_portrait(settings):
    upload = respx.post("https://api.heygen.com/v3/assets").respond(json={"data": {"asset_id": "a1"}})
    create = respx.post("https://api.heygen.com/v3/videos").respond(json={"data": {"video_id": "v1", "status": "pending"}})
    avatar = heygen(settings)

    asset_id = await avatar.upload_audio(b"RIFF....", filename="voice.wav", content_type="audio/wav")
    video_id = await avatar.create_video(avatar_id=avatar.default_avatar_id, audio_asset_id=asset_id, title="abs")

    assert (asset_id, video_id) == ("a1", "v1")
    assert upload.calls.last.request.headers["x-api-key"] == "hg-key"
    assert b'name="file"; filename="voice.wav"' in upload.calls.last.request.content
    sent = json.loads(create.calls.last.request.content)
    assert sent == {"type": "avatar", "avatar_id": "av1", "aspect_ratio": "9:16", "resolution": "1080p", "fit": "cover",
                    "audio_asset_id": "a1", "title": "abs", "engine": {"type": "heygen-avatar-6"}}


@respx.mock
async def test_heygen_status(settings):
    respx.get("https://api.heygen.com/v3/videos/v1").mock(side_effect=[
        httpx.Response(200, json={"data": {"status": "processing"}}),
        httpx.Response(200, json={"data": {"status": "completed", "video_url": "https://hg.test/v1.mp4", "duration": 12.5}}),
        httpx.Response(200, json={"data": {"status": "failed", "failure_message": "avatar not found"}}),
    ])
    avatar = heygen(settings)
    assert (await avatar.status("v1"))["status"] == "running"
    assert await avatar.status("v1") == {"status": "succeeded", "video_url": "https://hg.test/v1.mp4", "error": None, "seconds": 12.5}
    assert (await avatar.status("v1"))["error"] == "avatar not found"


async def test_heygen_needs_key_and_one_audio_source(settings):
    with pytest.raises(NotConfigured):
        await Avatar(settings).create_video(avatar_id="a", audio_url="https://x")
    with pytest.raises(IntegrationError, match="exactly one"):
        await heygen(settings).create_video(avatar_id="a")


# --- Sync ----------------------------------------------------------------


def sync(settings):
    lipsync = LipSync(settings.model_copy(update={"sync_api_key": "sync-key"}))
    lipsync.poll_seconds = 0
    return lipsync


@respx.mock
async def test_sync_lip_syncs_and_downloads(settings):
    create = respx.post("https://api.sync.so/v2/generate").respond(201, json={"id": "g1", "status": "PENDING"})
    respx.get("https://api.sync.so/v2/generate/g1").mock(side_effect=[
        httpx.Response(200, json={"id": "g1", "status": "PROCESSING"}),
        httpx.Response(200, json={"id": "g1", "status": "COMPLETED", "outputUrl": "https://sync.test/out.mp4"}),
    ])
    respx.get("https://sync.test/out.mp4").respond(content=b"SYNCED")

    data = await sync(settings).sync(video_url="https://s3.test/avatar.mp4", audio_url="https://s3.test/voice.mp3")

    assert data == b"SYNCED"
    sent = json.loads(create.calls.last.request.content)
    assert create.calls.last.request.headers["x-api-key"] == "sync-key"
    assert sent == {"model": "sync-3", "options": {"sync_mode": "bounce"},
                    "input": [{"type": "video", "url": "https://s3.test/avatar.mp4"}, {"type": "audio", "url": "https://s3.test/voice.mp3"}]}


@respx.mock
async def test_sync_no_op_and_failure(settings):
    respx.post("https://api.sync.so/v2/generate").respond(201, json={"id": "g2"})
    respx.get("https://api.sync.so/v2/generate/g2").mock(side_effect=[
        httpx.Response(200, json={"status": "NO_OP", "error": "no face found"}),
        httpx.Response(200, json={"status": "REJECTED", "errorCode": "generation_input_video_inaccessible"}),
    ])
    lipsync = sync(settings)
    assert await lipsync.sync(video_url="https://a", audio_url="https://b") is None
    with pytest.raises(IntegrationError, match="inaccessible"):
        await lipsync.sync(video_url="https://a", audio_url="https://b")


# --- Voice: ElevenLabs, then OpenAI --------------------------------------


class FakeRealtime:
    """Stands in for client.realtime.connect(): replays events and records response.create."""

    def __init__(self, events):
        self.events = events
        self.created = []
        self.model = None

    def connect(self, *, model):
        self.model = model
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    @property
    def response(self):
        return SimpleNamespace(create=self._create)

    async def _create(self, *, response):
        self.created.append(response)

    def __aiter__(self):
        return self._iter()

    async def _iter(self):
        for event in self.events:
            yield event


def audio_events(*chunks, status="completed"):
    import base64

    events = [SimpleNamespace(type="response.output_audio.delta", delta=base64.b64encode(c).decode()) for c in chunks]
    return [*events, SimpleNamespace(type="response.done", response=SimpleNamespace(status=status))]


def openai_voice(settings, events, **update):
    realtime = FakeRealtime(events)
    voice = Voice(settings.model_copy(update=update), openai_client=SimpleNamespace(realtime=realtime))
    return voice, realtime


@respx.mock
async def test_voice_uses_elevenlabs_first(settings):
    respx.post("https://api.elevenlabs.io/v1/text-to-speech/voice-1").respond(content=b"MP3")
    voice, realtime = openai_voice(settings, [], elevenlabs_api_key="el", elevenlabs_voice_id="voice-1")

    speech = await voice.speak("Hello")

    assert (speech.audio, speech.extension, speech.provider) == (b"MP3", "mp3", "elevenlabs")
    assert not realtime.created


@respx.mock
async def test_voice_falls_back_to_openai_as_wav(settings):
    respx.post("https://api.elevenlabs.io/v1/text-to-speech/voice-1").respond(401, json={"detail": "bad key"})
    voice, realtime = openai_voice(settings, audio_events(b"\x01\x00\x02\x00", b"\x03\x00"),
                                   elevenlabs_api_key="el", elevenlabs_voice_id="voice-1")

    speech = await voice.speak("Ten minutes a day.")

    assert (speech.provider, speech.content_type) == ("openai", "audio/wav")
    with wave.open(io.BytesIO(speech.audio)) as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getnframes()) == (24000, 1, 3)
    sent = realtime.created[0]
    assert realtime.model == "gpt-realtime-2.1-mini"
    assert sent["audio"]["output"]["voice"] == "marin"
    assert sent["input"][0]["content"][0]["text"] == "Ten minutes a day."


async def test_voice_reports_both_failures(settings):
    voice, _ = openai_voice(settings, audio_events(b"\x01", status="incomplete"))
    with pytest.raises(IntegrationError, match="OpenAI"):
        await voice.speak("Hi")
    with pytest.raises(NotConfigured):
        await Voice(settings).speak("Hi")


# --- Cache ---------------------------------------------------------------


async def test_memory_cache_expires_and_null_cache_stores_nothing():
    from app.services.cache import MemoryCache, NullCache, cached

    cache, calls = MemoryCache(max_entries=2), []

    async def lookup():
        calls.append(1)
        return {"n": len(calls)}

    assert await cached(cache, "t", ["a"], 60, lookup) == {"n": 1}
    assert await cached(cache, "t", ["a"], 60, lookup) == {"n": 1}  # reused
    assert await cached(cache, "t", ["b"], 60, lookup) == {"n": 2}
    await cache.set("x", 1, 60)
    await cache.set("y", 2, 60)  # max 2 entries: the oldest go
    assert len(cache._items) == 2
    await cache.set("gone", 1, -1)
    assert await cache.get("gone") is None
    assert await NullCache().get("anything") is None


async def test_redis_cache_round_trip_and_survives_errors():
    from app.services.cache import RedisCache

    class FakeRedis:
        def __init__(self):
            self.data, self.fail = {}, False

        async def get(self, key):
            if self.fail:
                raise ConnectionError("redis is down")
            return self.data.get(key)

        async def set(self, key, value, ex):
            if self.fail:
                raise ConnectionError("redis is down")
            self.data[key] = value

    client = FakeRedis()
    cache = RedisCache("redis://test", client=client)
    await cache.set("k", {"a": [1, 2]}, 30)
    assert await cache.get("k") == {"a": [1, 2]}
    client.fail = True
    assert await cache.get("k") is None  # an outage means "not cached", never an error
    await cache.set("k2", 1, 30)


@respx.mock
async def test_youtube_search_is_reused_from_the_cache(services):
    from datetime import datetime, timedelta, timezone

    yt = services.integrations.get("youtube")
    yt.settings = yt.settings.model_copy(update={"google_api_key": "api-key"})
    search = respx.get("https://www.googleapis.com/youtube/v3/search").respond(json={"items": [{"id": {"videoId": "v1"}}]})
    respx.get("https://www.googleapis.com/youtube/v3/videos").respond(
        json={"items": [{"id": "v1", "snippet": {"title": "Abs"}, "statistics": {"viewCount": "5"}}]})

    since = datetime.now(timezone.utc) - timedelta(days=14)
    first = await yt.search_videos("abs", region="IN", published_after=since)
    again = await yt.search_videos("abs", region="IN", published_after=since + timedelta(minutes=5))  # same day

    assert first == again and search.call_count == 1
    assert services.cache.kind == "memory"


def test_cache_off_and_redis_choice(settings):
    from app.services.cache import NullCache, RedisCache, create_cache

    assert isinstance(create_cache(settings.model_copy(update={"cache_ttl_hours": 0})), NullCache)
    assert isinstance(create_cache(settings.model_copy(update={"cache_url": "redis://localhost:6390/0"})), RedisCache)
