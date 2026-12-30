"""Integrations against mocked platform APIs (respx), including a full login + publish."""

import json
from urllib.parse import parse_qs, urlparse

import httpx
import respx
from app.integrations.base import OAuthToken, PublishRequest
from app.services import integration_service
from app.workers.jobs import publish_post


@respx.mock
async def test_youtube_search_returns_stats(services):
    yt = services.integrations.get("youtube")
    yt.settings = yt.settings.model_copy(update={"google_api_key": "api-key"})
    respx.get("https://www.googleapis.com/youtube/v3/search").respond(json={"items": [{"id": {"videoId": "v1"}}]})
    videos = respx.get("https://www.googleapis.com/youtube/v3/videos").respond(
        json={"items": [{"id": "v1", "snippet": {"title": "Abs in 5 min", "channelTitle": "Fit"},
                         "statistics": {"viewCount": "1200", "likeCount": "90"}}]}
    )

    results = await yt.search_videos("home workout", region="IN")

    assert results[0]["views"] == 1200 and results[0]["url"].endswith("v1")
    assert videos.calls.last.request.url.params["key"] == "api-key"


@respx.mock
async def test_youtube_resumable_upload(services):
    yt = services.integrations.get("youtube")
    respx.get("https://cdn.test/final.mp4").respond(content=b"VIDEO")
    init = respx.post("https://www.googleapis.com/upload/youtube/v3/videos").respond(
        200, headers={"Location": "https://upload.test/session-1"}
    )
    upload = respx.put("https://upload.test/session-1").respond(json={"id": "vid123"})

    result = await yt.publish(OAuthToken("tok"), PublishRequest(video_url="https://cdn.test/final.mp4", caption="Try this", title="5 min abs"))

    assert result.post_id == "vid123" and result.url.endswith("vid123")
    sent = json.loads(init.calls.last.request.content)
    assert sent["snippet"]["title"] == "5 min abs" and sent["status"]["privacyStatus"] == "public"
    assert init.calls.last.request.headers["X-Upload-Content-Length"] == "5"
    assert upload.calls.last.request.content == b"VIDEO"


@respx.mock
async def test_instagram_reel_publish_waits_for_processing(services):
    ig = services.integrations.get("instagram")
    ig.poll_seconds = 0
    graph = f"https://graph.instagram.com/{services.settings.meta_graph_version}"
    create = respx.post(f"{graph}/1784/media").respond(json={"id": "c1"})
    respx.get(f"{graph}/c1").mock(side_effect=[
        httpx.Response(200, json={"status_code": "IN_PROGRESS"}),
        httpx.Response(200, json={"status_code": "FINISHED"}),
    ])
    respx.post(f"{graph}/1784/media_publish").respond(json={"id": "m1"})
    respx.get(f"{graph}/m1").respond(json={"permalink": "https://instagram.com/reel/m1"})

    result = await ig.publish(OAuthToken("tok", account_id="1784"), PublishRequest(video_url="https://cdn.test/v.mp4", caption="hi"))

    assert (result.post_id, result.url) == ("m1", "https://instagram.com/reel/m1")
    params = create.calls.last.request.url.params
    assert params["media_type"] == "REELS" and params["is_ai_generated"] == "true"


@respx.mock
async def test_tiktok_posts_privately_until_audited(services):
    tt = services.integrations.get("tiktok")
    respx.post("https://open.tiktokapis.com/v2/post/publish/creator_info/query/").respond(
        json={"data": {"privacy_level_options": ["SELF_ONLY", "MUTUAL_FOLLOW_FRIENDS"]}, "error": {"code": "ok"}}
    )
    init = respx.post("https://open.tiktokapis.com/v2/post/publish/video/init/").respond(
        json={"data": {"publish_id": "p_1"}, "error": {"code": "ok"}}
    )

    result = await tt.publish(OAuthToken("tok"), PublishRequest(video_url="https://cdn.test/v.mp4", caption="caption"))

    body = json.loads(init.calls.last.request.content)
    assert body["post_info"]["privacy_level"] == "SELF_ONLY"
    assert body["source_info"] == {"source": "PULL_FROM_URL", "video_url": "https://cdn.test/v.mp4"}
    assert (result.post_id, result.status) == ("p_1", "processing")


@respx.mock
async def test_reddit_hot_posts(services):
    reddit = services.integrations.get("sources.reddit")
    respx.post("https://www.reddit.com/api/v1/access_token").respond(json={"access_token": "app-token", "expires_in": 3600})
    listing = respx.get("https://oauth.reddit.com/r/fitness/hot").respond(
        json={"data": {"children": [{"data": {"id": "a", "title": "Best home routine?", "score": 50, "num_comments": 12, "permalink": "/r/fitness/a"}}]}}
    )

    posts = await reddit.posts("fitness")

    assert posts[0]["title"] == "Best home routine?" and posts[0]["url"] == "https://www.reddit.com/r/fitness/a"
    assert listing.calls.last.request.headers["Authorization"] == "Bearer app-token"


@respx.mock
async def test_tiktok_login_then_publish_job_end_to_end(services):
    """Connect TikTok through OAuth, then the publish job posts the approved video."""
    url = await integration_service.start_oauth(services, "ws1", "tiktok")
    state = parse_qs(urlparse(url).query)["state"][0]
    respx.post("https://open.tiktokapis.com/v2/oauth/token/").respond(
        json={"access_token": "user-token", "refresh_token": "r", "expires_in": 86400, "open_id": "open-1", "scope": "video.publish"}
    )

    connected = await integration_service.finish_oauth(services, "tiktok", "auth-code", state)
    assert connected["workspace_id"] == "ws1"
    token = await integration_service.get_token(services, "ws1", "tiktok")
    assert token.access_token == "user-token" and token.account_id == "open-1"
    assert "user-token" not in json.dumps(await services.store.get_token("ws1", "social.tiktok"))  # stored encrypted

    respx.post("https://open.tiktokapis.com/v2/post/publish/creator_info/query/").respond(
        json={"data": {"privacy_level_options": ["PUBLIC_TO_EVERYONE", "SELF_ONLY"]}, "error": {"code": "ok"}}
    )
    respx.post("https://open.tiktokapis.com/v2/post/publish/video/init/").respond(json={"data": {"publish_id": "p_9"}, "error": {"code": "ok"}})
    await services.store.create_job({
        "id": "job_1", "workspace_id": "ws1", "platforms": ["tiktok", "youtube"], "status": "approved", "topic": "abs",
        "state": {"final_video": {"video_url": "https://cdn.test/final.mp4"}, "post_caption": "5 min abs"},
        "history": [], "created_at": 0, "updated_at": 0,
    })

    await publish_post({"services": services}, "job_1")

    job = await services.store.get_job("job_1")
    assert job["status"] == "published"  # TikTok worked; YouTube wasn't connected
    assert job["state"]["post_ids"]["tiktok"]["post_id"] == "p_9"
    assert "not connected" in job["state"]["publish_errors"]["youtube"]


async def test_oauth_state_cannot_be_reused(services):
    url = await integration_service.start_oauth(services, "ws1", "youtube")
    state = parse_qs(urlparse(url).query)["state"][0]
    await services.store.pop_oauth_state(state)
    try:
        await integration_service.finish_oauth(services, "youtube", "code", state)
    except Exception as exc:  # noqa: BLE001
        assert "expired or invalid" in str(exc)
    else:
        raise AssertionError("reused state was accepted")
