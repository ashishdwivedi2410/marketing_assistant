"""Runway and Veo start jobs and report their status correctly."""

from types import SimpleNamespace

import pytest
from app.llm.base import ProviderNotConfigured, VideoRequest
from app.llm.providers.video.runway import RunwayProvider
from app.llm.providers.video.veo import VeoProvider

from tests.test_text_providers import Recorder


def runway_client(create_result, *task_results):
    return SimpleNamespace(
        text_to_video=SimpleNamespace(create=Recorder(create_result)),
        image_to_video=SimpleNamespace(create=Recorder(create_result)),
        tasks=SimpleNamespace(retrieve=Recorder(*task_results)),
    )


async def test_runway_text_to_video_uses_portrait_ratio(settings):
    client = runway_client(SimpleNamespace(id="task-1"))
    provider = RunwayProvider(settings, client=client)

    job = await provider.start(VideoRequest(prompt="city timelapse", duration_seconds=6))

    sent = client.text_to_video.create.calls[0]
    assert sent == {"model": "gen4.5", "prompt_text": "city timelapse", "ratio": "720:1280", "duration": 6}
    assert (job.job_id, job.status, job.provider) == ("task-1", "pending", "runway")
    assert not client.image_to_video.create.calls


async def test_runway_uses_image_to_video_when_image_given(settings):
    client = runway_client(SimpleNamespace(id="task-2"))
    provider = RunwayProvider(settings, client=client)

    await provider.start(VideoRequest(prompt="animate", image_url="https://cdn/x.png", aspect_ratio="16:9"))

    sent = client.image_to_video.create.calls[0]
    assert sent["prompt_image"] == "https://cdn/x.png" and sent["ratio"] == "1280:720"


@pytest.mark.parametrize(
    ("task", "status", "url", "error"),
    [
        (SimpleNamespace(status="THROTTLED"), "pending", None, None),
        (SimpleNamespace(status="RUNNING"), "running", None, None),
        (SimpleNamespace(status="SUCCEEDED", output=["https://runway/out.mp4"]), "succeeded", "https://runway/out.mp4", None),
        (SimpleNamespace(status="FAILED", failure="content moderation"), "failed", None, "content moderation"),
    ],
)
async def test_runway_status_mapping(settings, task, status, url, error):
    provider = RunwayProvider(settings, client=runway_client(None, task))

    job = await provider.status("task-1", "gen4.5")

    assert (job.status, job.video_url, job.error) == (status, url, error)


def veo_settings(settings):
    return settings.model_copy(update={"gemini_api_key": "g-key", "veo_model": "veo-model-x"})


async def test_veo_starts_operation_with_config(settings):
    generate = Recorder(SimpleNamespace(name="operations/abc", done=False))
    client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_videos=generate)))
    provider = VeoProvider(veo_settings(settings), client=client)

    job = await provider.start(VideoRequest(prompt="drone shot", duration_seconds=8))

    sent = generate.calls[0]
    assert sent["model"] == "veo-model-x" and sent["image"] is None
    assert sent["config"].aspect_ratio == "9:16" and sent["config"].duration_seconds == 8
    assert (job.job_id, job.status) == ("operations/abc", "running")


async def test_veo_status_returns_video_uri(settings):
    done = SimpleNamespace(
        done=True, error=None,
        response=SimpleNamespace(generated_videos=[SimpleNamespace(video=SimpleNamespace(uri="https://gen/v.mp4"))]),
    )
    get = Recorder(SimpleNamespace(done=False, error=None, response=None), done)
    client = SimpleNamespace(aio=SimpleNamespace(operations=SimpleNamespace(get=get)))
    provider = VeoProvider(veo_settings(settings), client=client)

    assert (await provider.status("operations/abc", "veo-model-x")).status == "running"
    job = await provider.status("operations/abc", "veo-model-x")
    assert (job.status, job.video_url) == ("succeeded", "https://gen/v.mp4")
    assert get.calls[0].name == "operations/abc"


async def test_veo_needs_a_model(settings):
    provider = VeoProvider(settings.model_copy(update={"gemini_api_key": "g-key"}))
    assert not provider.is_configured()
    with pytest.raises(ProviderNotConfigured):
        await provider.start(VideoRequest(prompt="x"))
