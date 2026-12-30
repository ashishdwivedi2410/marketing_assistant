"""check_keys.py: skips keys that aren't set, reads the platforms' answers right, and never shows a key."""

import sys
from pathlib import Path

import httpx
import pytest
import respx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_keys  # noqa: E402
from check_keys import FAIL, PASS, SKIP, UNSURE, KeyChecker, redact, render  # noqa: E402


@pytest.fixture
def make_checker():
    from app.core.config import Settings

    async def make(**values):
        settings = Settings(_env_file=None, **{k.lower(): v for k, v in values.items() if not k.startswith("EC2")})
        env = {k: v for k, v in values.items() if k.startswith("EC2") or k == "DOMAIN"}
        http = httpx.AsyncClient()
        return KeyChecker(settings, env, None, http), http

    return make


async def test_keys_that_arent_set_are_skipped(make_checker):
    checker, http = await make_checker()
    results = await checker.run(("ai", "media", "platforms", "deploy"))
    await http.aclose()
    statuses = {r.name: r.status for r in results}
    assert statuses["Anthropic (Claude)"] == SKIP and statuses["TikTok"] == SKIP
    assert statuses["Deploy settings"] == SKIP  # only checked in GitHub
    google = next(r for r in results if r.name.startswith("Google login"))
    assert google.detail == "add GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET"


@respx.mock
async def test_google_login_reads_the_error(make_checker):
    route = respx.post("https://oauth2.googleapis.com/token")
    checker, http = await make_checker(GOOGLE_CLIENT_ID="id", GOOGLE_CLIENT_SECRET="secret")
    route.respond(400, json={"error": "invalid_grant", "error_description": "Malformed auth code."})
    assert (await checker.google_login())[0] == PASS
    route.respond(401, json={"error": "invalid_client", "error_description": "Unauthorized"})
    assert (await checker.google_login())[0] == FAIL
    sent = route.calls.last.request.content.decode()
    assert "livetestingserver.com%2Fapi%2Fintegrations%2Fyoutube%2Fcallback" in sent
    await http.aclose()


@respx.mock
async def test_tiktok_meta_and_reddit(make_checker):
    checker, http = await make_checker(TIKTOK_CLIENT_KEY="k", TIKTOK_CLIENT_SECRET="s", META_APP_ID="123",
                                       META_APP_SECRET="s", REDDIT_CLIENT_ID="r", REDDIT_CLIENT_SECRET="s")
    respx.post("https://open.tiktokapis.com/v2/oauth/token/").respond(json={"error": "invalid_client", "error_description": "Client key or secret is incorrect."})
    assert await checker.tiktok() == (FAIL, "TikTok answered: invalid_client Client key or secret is incorrect.")

    respx.get(url__regex=r"https://graph\.facebook\.com/v[\d.]+/oauth/access_token").respond(json={"access_token": "app|token"})
    respx.get(url__regex=r"https://graph\.facebook\.com/v[\d.]+/123").respond(json={"name": "Marketing Driver"})
    assert await checker.meta() == (PASS, 'app ID and secret accepted (app "Marketing Driver"); used for Facebook')

    reddit = respx.post("https://www.reddit.com/api/v1/access_token")
    reddit.respond(403, text="<html>blocked</html>")
    assert (await checker.reddit())[0] == UNSURE
    reddit.respond(401, json={"message": "Unauthorized"})
    assert (await checker.reddit())[0] == FAIL
    await http.aclose()


@respx.mock
async def test_heygen_checks_the_avatar_and_webhook_token(make_checker):
    checker, http = await make_checker(HEYGEN_API_KEY="hg", HEYGEN_AVATAR_ID="look1", META_WEBHOOK_VERIFY_TOKEN="tok")
    respx.get("https://api.heygen.com/v3/users/me").respond(json={"data": {"billing_type": "subscription",
        "subscription": {"plan": "pro", "credits": {"premium_credits": {"remaining": 40}}}}})
    look = respx.get("https://api.heygen.com/v3/avatars/looks/look1")
    look.respond(json={"data": {"id": "look1", "name": "Riya"}})
    assert await checker.heygen() == (PASS, 'plan pro, 40 premium credits left; avatar "Riya" found')
    look.respond(404, json={"error": {"message": "not found"}})
    assert (await checker.heygen())[0] == FAIL

    hook = respx.get("https://livetestingserver.com/api/webhooks/meta")
    hook.respond(text="key-check-123")
    assert (await checker.meta_webhook())[0] == PASS
    hook.respond(403)
    assert (await checker.meta_webhook())[0] == FAIL
    hook.mock(side_effect=httpx.ConnectError("no route"))
    assert (await checker.meta_webhook())[0] == UNSURE
    await http.aclose()


async def test_errors_become_failures_and_keys_are_hidden(make_checker, monkeypatch):
    checker, http = await make_checker(OPENAI_API_KEY="sk-very-secret-key")

    async def boom():
        raise RuntimeError("bad key sk-very-secret-key")

    monkeypatch.setattr(checker, "openai", boom)
    result = await checker.run_one(checker.checks()[0].__class__("ai", "OpenAI", ("OPENAI_API_KEY",), boom))
    await http.aclose()
    assert result.status == FAIL
    assert redact(result.detail, ["sk-very-secret-key"]) == "bad key ***"
    table = render([result], markdown=True)
    assert "| ❌ |" in table and "1 failed" in table


def test_github_mode_uses_the_deploy_values(monkeypatch):
    import json

    monkeypatch.setenv("SECRETS_JSON", json.dumps({"XAI_API_KEY": "xai-1", "EC2_HOST": "1.2.3.4", "JWT_SECRET": "short"}))
    monkeypatch.setenv("VARS_JSON", json.dumps({"GROK_MODEL": "grok-test"}))
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    settings, env, problems, hidden = check_keys.load("all")
    assert settings.xai_api_key == "xai-1" and settings.grok_model == "grok-test"
    assert env["EC2_HOST"] == "1.2.3.4"
    assert any("JWT_SECRET" in p for p in problems) and any("S3_BUCKET" in p for p in problems)
    assert "xai-1" in hidden
