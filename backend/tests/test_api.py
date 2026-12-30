"""The HTTP API end to end: login, settings, model calls, jobs, approval, integrations, webhooks."""

import hashlib
import hmac
import json
from urllib.parse import parse_qs, urlparse

from tests.conftest import FakeText, wait_for

INTERNAL = {"X-Internal-Key": "internal-test-key"}


def use_fake_text(app, settings, **flags):
    services = app.state.services
    fakes = {name: FakeText(settings, name, **flags.get(name, {})) for name in ("gpt", "claude", "gemini", "perplexity")}
    for name, fake in fakes.items():
        services.providers.register("text", name, fake)
    return fakes


# --- health and login -----------------------------------------------------


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["store"] == "memory" and body["queue"] == "in-process"


def test_register_login_and_me(client, auth):
    assert client.get("/api/auth/me", headers=auth["headers"]).json()["email"] == "owner@example.com"
    login = client.post("/api/auth/login", json={"email": "OWNER@example.com", "password": "password123"})
    assert login.status_code == 200 and login.json()["access_token"]
    assert client.post("/api/auth/login", json={"email": "owner@example.com", "password": "wrong-pass"}).status_code == 401
    duplicate = client.post("/api/auth/register", json={"email": "owner@example.com", "password": "password123", "name": "X"})
    assert duplicate.status_code == 400


def test_routes_need_login(client):
    assert client.get("/api/agents").status_code == 401
    assert client.get("/api/agents", headers={"Authorization": "Bearer not-a-token"}).status_code == 401


# --- settings and agents --------------------------------------------------


def test_provider_catalog_lists_all_models(client, auth):
    rows = client.get("/api/settings/llm/providers", headers=auth["headers"]).json()
    names = {(r["kind"], r["name"]) for r in rows}
    assert names == {
        ("text", "gpt"), ("text", "claude"), ("text", "gemini"), ("text", "perplexity"), ("text", "grok"),
        ("image", "gpt-image"), ("image", "gemini-image"), ("video", "runway"), ("video", "veo"), ("video", "kling"),
    }
    assert not any(r["configured"] for r in rows)  # no keys in tests


def test_agents_list_has_30_agents_in_6_teams(client, auth):
    body = client.get("/api/agents", headers=auth["headers"]).json()
    assert len(body["agents"]) == 30 and len(body["teams"]) == 6
    writer = client.get("/api/agents/writer_agent", headers=auth["headers"]).json()
    assert writer["effective"] == {"provider": "claude", "fallback": "gpt"}


def test_change_and_reset_an_agents_model(client, auth):
    h = auth["headers"]
    r = client.put("/api/settings/agents/writer_agent/llm", json={"provider": "gemini", "model": "gemini-x"}, headers=h)
    assert r.status_code == 200
    writer = client.get("/api/agents/writer_agent", headers=h).json()
    assert writer["effective"]["provider"] == "gemini" and writer["effective"]["fallback"] == "gpt"

    assert client.put("/api/settings/agents/writer_agent/llm", json={"provider": "runway"}, headers=h).status_code == 400
    assert client.put("/api/settings/agents/cuts_agent/llm", json={"provider": "gpt"}, headers=h).status_code == 400
    assert client.put("/api/settings/agents/nobody/llm", json={"provider": "gpt"}, headers=h).status_code == 400

    assert client.delete("/api/settings/agents/writer_agent/llm", headers=h).status_code == 204
    assert client.get("/api/agents/writer_agent", headers=h).json()["effective"]["provider"] == "claude"


def test_provider_test_button(client, auth, app, settings):
    assert client.post("/api/settings/llm/test", json={"provider": "gpt"}, headers=auth["headers"]).status_code == 400
    use_fake_text(app, settings)
    r = client.post("/api/settings/llm/test", json={"provider": "gpt"}, headers=auth["headers"])
    assert r.status_code == 200 and r.json()["text"] == "answer from gpt"


# --- model calls (how ai-agents use the backend) -------------------------


def test_agent_calls_text_with_internal_key(client, auth, app, settings):
    use_fake_text(app, settings)
    headers = {**INTERNAL, "X-Workspace-Id": auth["user"]["workspace_id"]}

    r = client.post("/api/llm/text", json={"agent": "writer_agent", "prompt": "Write a script"}, headers=headers)

    assert r.status_code == 200, r.text
    assert r.json()["provider"] == "claude"  # writer's default
    assert client.post("/api/llm/text", json={"agent": "writer_agent", "prompt": "x"}, headers={"X-Internal-Key": "wrong"}).status_code == 401


def test_saved_choice_applies_to_agent_calls(client, auth, app, settings):
    use_fake_text(app, settings)
    client.put("/api/settings/agents/writer_agent/llm", json={"provider": "perplexity"}, headers=auth["headers"])

    r = client.post("/api/llm/text", json={"agent": "writer_agent", "prompt": "x"}, headers=auth["headers"])

    assert r.json()["provider"] == "perplexity"
    usage = client.get("/api/analytics/usage", headers=auth["headers"]).json()
    assert usage["by_agent"]["writer_agent"]["calls"] == 1


def test_fallback_and_total_failure(client, auth, app, settings):
    use_fake_text(app, settings, claude={"fail": True})
    assert client.post("/api/llm/text", json={"agent": "writer_agent", "prompt": "x"}, headers=auth["headers"]).json()["provider"] == "gpt"

    use_fake_text(app, settings, claude={"fail": True}, gpt={"fail": True})
    r = client.post("/api/llm/text", json={"agent": "writer_agent", "prompt": "x"}, headers=auth["headers"])
    assert r.status_code == 502 and "every provider failed" in r.json()["detail"]


def test_text_call_needs_prompt_and_known_agent(client, auth):
    h = auth["headers"]
    assert client.post("/api/llm/text", json={"agent": "writer_agent"}, headers=h).status_code == 400
    assert client.post("/api/llm/text", json={"agent": "cuts_agent", "prompt": "x"}, headers=h).status_code == 400


# --- pipeline and approval -------------------------------------------------


def test_job_waits_for_agents_until_ai_agents_exists(client, auth):
    h = auth["headers"]
    r = client.post("/api/pipeline/jobs", json={"topic": "home workouts", "platforms": ["youtube", "instagram"]}, headers=h)
    assert r.status_code == 201 and r.json()["status"] == "queued"
    job_id = r.json()["id"]

    job = wait_for(lambda: (j := client.get(f"/api/pipeline/jobs/{job_id}", headers=h).json())["status"] == "waiting_for_agents" and j)
    assert [step["status"] for step in job["history"]] == ["queued", "waiting_for_agents"]
    assert client.post("/api/pipeline/jobs", json={"platforms": ["myspace"]}, headers=h).status_code == 404
    assert client.get("/api/pipeline/jobs/job_missing", headers=h).status_code == 404


def _awaiting_job(client, app, auth) -> str:
    h = auth["headers"]
    job_id = client.post("/api/pipeline/jobs", json={"platforms": ["youtube"]}, headers=h).json()["id"]
    wait_for(lambda: client.get(f"/api/pipeline/jobs/{job_id}", headers=h).json()["status"] == "waiting_for_agents")
    app.state.services.store.jobs[job_id]["status"] = "awaiting_approval"  # what the pipeline does at the Desk
    return job_id


def test_approve_hands_the_job_back_to_the_pipeline(client, app, auth):
    h = auth["headers"]
    job_id = _awaiting_job(client, app, auth)
    assert [j["id"] for j in client.get("/api/approval/queue", headers=h).json()] == [job_id]

    approved = client.post(f"/api/approval/{job_id}/approve", headers=h).json()
    assert approved["status"] == "approved" and approved["state"]["approval_status"] == "approved"

    # the pipeline (Schedule -> Uploader -> Analytics) runs next; here ai-agents isn't installed
    job = wait_for(lambda: (j := client.get(f"/api/pipeline/jobs/{job_id}", headers=h).json())["history"][-1]["status"] == "waiting_for_agents" and j)
    assert [s["status"] for s in job["history"]][-2:] == ["approved", "waiting_for_agents"]
    assert client.post(f"/api/approval/{job_id}/approve", headers=h).status_code == 409


def test_job_inputs_go_into_the_pipeline_state(client, auth):
    h = auth["headers"]
    body = {"platforms": ["youtube"], "inputs": {"niche": "home fitness", "region": "IN"}}
    job = client.post("/api/pipeline/jobs", json=body, headers=h).json()
    assert job["state"] == {"niche": "home fitness", "region": "IN"}
    bad = client.post("/api/pipeline/jobs", json={"platforms": ["youtube"], "inputs": {"password": "x"}}, headers=h)
    assert bad.status_code == 400 and "Unknown inputs" in bad.json()["detail"]


def test_reject_and_request_changes(client, app, auth):
    h = auth["headers"]
    job_id = _awaiting_job(client, app, auth)
    r = client.post(f"/api/approval/{job_id}/reject", json={"reason": "off brand"}, headers=h)
    assert r.json()["status"] == "rejected" and r.json()["state"]["reviewer_notes"] == "off brand"

    job_id = _awaiting_job(client, app, auth)
    r = client.post(f"/api/approval/{job_id}/changes", json={"notes": "shorter hook"}, headers=h)
    assert r.json()["status"] == "changes_requested"


# --- integrations -----------------------------------------------------------


def test_integrations_list_and_youtube_login_link(client, auth):
    h = auth["headers"]
    rows = {r["name"]: r for r in client.get("/api/integrations", headers=h).json()}
    assert len(rows) == 18
    assert rows["social.youtube"]["implemented"] and rows["social.youtube"]["configured"]
    assert not rows["social.x"]["implemented"]

    url = client.get("/api/integrations/youtube/connect", headers=h).json()["auth_url"]
    query = parse_qs(urlparse(url).query)
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth")
    assert query["redirect_uri"] == ["http://api.test/api/integrations/youtube/callback"]
    assert query["access_type"] == ["offline"] and query["state"][0]

    assert client.get("/api/integrations/x/connect", headers=h).status_code == 501
    assert client.get("/api/integrations/shopify/connect", headers=h).status_code == 400


def test_bad_login_callback_redirects_with_error(client):
    r = client.get("/api/integrations/youtube/callback?code=abc&state=forged", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"].startswith("http://app.test/integrations?error=")


def test_shopify_credentials(client, auth):
    h = auth["headers"]
    assert client.put("/api/integrations/shopify/credentials", json={"shop_domain": "x.myshopify.com"}, headers=h).status_code == 400
    r = client.put("/api/integrations/commerce.shopify/credentials", json={"shop_domain": "x.myshopify.com", "access_token": "shpat"}, headers=h)
    assert r.status_code == 204
    rows = {r["name"]: r for r in client.get("/api/integrations", headers=h).json()}
    assert rows["commerce.shopify"]["connected"] and rows["commerce.shopify"]["account_name"] == "x.myshopify.com"
    assert client.delete("/api/integrations/commerce.shopify", headers=h).status_code == 204


# --- webhooks ---------------------------------------------------------------


def test_meta_webhook_verification(client):
    ok = client.get("/api/webhooks/meta", params={"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "42"})
    assert ok.status_code == 200 and ok.text == "42"
    assert client.get("/api/webhooks/meta", params={"hub.mode": "subscribe", "hub.verify_token": "nope"}).status_code == 403


def test_meta_webhook_signature(app, settings):
    from app.main import create_app
    from fastapi.testclient import TestClient

    signed_app = create_app(settings.model_copy(update={"meta_app_secret": "app-secret"}))
    with TestClient(signed_app) as c:
        body = json.dumps({"object": "instagram"}).encode()
        sig = "sha256=" + hmac.new(b"app-secret", body, hashlib.sha256).hexdigest()
        assert c.post("/api/webhooks/meta", content=body, headers={"X-Hub-Signature-256": sig}).status_code == 200
        assert c.post("/api/webhooks/meta", content=body, headers={"X-Hub-Signature-256": "sha256=bad"}).status_code == 401
        assert signed_app.state.services.store.events[0]["payload"] == {"object": "instagram"}


# --- media preview links ------------------------------------------------------


def test_media_links_for_local_files(client, app, auth, tmp_path):
    services = app.state.services
    services.settings = services.settings.model_copy(update={"ai_agents_media_dir": str(tmp_path)})
    video = tmp_path / "ws" / "job" / "final_video.mp4"
    video.parent.mkdir(parents=True)
    video.write_bytes(b"MP4DATA")
    h = auth["headers"]
    job_id = client.post("/api/pipeline/jobs", json={"platforms": ["youtube"]}, headers=h).json()["id"]
    services.store.jobs[job_id]["state"].update({"final_video": {"local_path": str(video)},
                                                 "cover_options": [{"url": "https://cdn.test/c.png"}],
                                                 "voice_track": {"local_path": "/etc/passwd"}})

    link = client.get(f"/api/pipeline/jobs/{job_id}/media/final_video", headers=h).json()["url"]
    assert link.startswith("http://api.test/api/media/local/")
    served = client.get(link.replace("http://api.test", ""))
    assert served.status_code == 200 and served.content == b"MP4DATA" and served.headers["content-type"] == "video/mp4"

    assert client.get(f"/api/pipeline/jobs/{job_id}/media/cover_options?index=0", headers=h).json()["url"] == "https://cdn.test/c.png"
    outside = client.get(f"/api/pipeline/jobs/{job_id}/media/voice_track", headers=h).json()["url"]
    assert client.get(outside.replace("http://api.test", "")).status_code == 404  # outside the media folder
    assert client.get("/api/media/local/forged").status_code == 403
    assert client.get(f"/api/pipeline/jobs/{job_id}/media/rough_cut", headers=h).status_code == 404
