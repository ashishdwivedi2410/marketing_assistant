"""Tests every AI and platform key with a small, safe request, and shows the results as a table.

GitHub Actions runs it from .github/workflows/check-keys.yml (Actions tab -> Check API keys ->
Run workflow), with the same Secrets and Variables the deploy uses. You can also run it on your
own machine against backend/.env:

    pip install -r backend/requirements.txt
    python devops/scripts/check_keys.py                 # everything
    python devops/scripts/check_keys.py --only ai       # ai, media, platforms or deploy

What each group does. Nothing is posted, rendered or uploaded:
  ai         one tiny message to each text model (a few hundred tokens in all, well under one
             US cent), plus a look-up of the image, voice, caption and video model names, and
             the Kling and Runway keys
  media      account or search look-ups: ElevenLabs, HeyGen (and your avatar ID), Sync, Pexels
  platforms  app-login checks that need no user account (Google, Meta, Instagram, TikTok,
             Reddit), one YouTube look-up (1 quota unit), and the live Meta webhook token
  deploy     the required deploy settings, and an SSH login to the server with the deploy key
Keys are never printed. The exit code is 1 when a key that is set doesn't work.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

PASS, FAIL, SKIP, UNSURE = "works", "failed", "not set", "check"
ICON = {PASS: "✅", FAIL: "❌", SKIP: "⚪", UNSURE: "🟡"}
GROUPS = ("ai", "media", "platforms", "deploy")
TIMEOUT_SECONDS = 60
CHECK_CODE = "key-check"  # a made-up login code: the platforms reject it, but say whether the app keys are right
PROMPT = "Reply with the single word OK."


@dataclass
class Result:
    group: str
    name: str
    keys: str
    status: str
    detail: str


@dataclass
class Check:
    group: str
    name: str
    keys: tuple[str, ...]  # all must be set, or the check is skipped
    run: Callable[[], Awaitable[tuple[str, str]]]


class KeyChecker:
    def __init__(self, settings: Any, env: dict[str, str], deploy_problems: list[str] | None,
                 http: httpx.AsyncClient):
        self.s = settings
        self.env = env  # values the server would get, plus the deploy-only secrets
        self.deploy_problems = deploy_problems  # None when not running in GitHub
        self.http = http
        self.domain = env.get("DOMAIN") or "livetestingserver.com"

    # --- helpers -------------------------------------------------------------------------

    def value(self, name: str) -> str:
        return str(self.env.get(name) or getattr(self.s, name.lower(), "") or "")

    async def ask(self, provider_cls: type, **request: Any) -> tuple[str, str]:
        from app.llm.base import TextRequest

        result = await provider_cls(self.s).generate(TextRequest.from_prompt(PROMPT, max_tokens=200, **request))
        reply = (result.text or "").strip().replace("\n", " ")[:20]
        return PASS, f"{result.model} replied" + (f' "{reply}"' if reply else "")

    async def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.http.get(url, **kwargs)

    async def model_problems(self, lookups: dict[str, Callable[[str], Awaitable[httpx.Response]]],
                             names: dict[str, str]) -> list[str]:
        """Looks up model names (label -> model). Returns what isn't available."""
        problems = []
        for label, model in names.items():
            if not model:
                continue
            response = await lookups[label](model)
            if response.status_code == 404:
                problems.append(f"{label} model {model} isn't available to this key")
            elif response.is_error:
                problems.append(f"{label} model {model}: HTTP {response.status_code}")
        return problems

    # --- AI models -----------------------------------------------------------------------

    async def openai(self) -> tuple[str, str]:
        from app.llm.providers.text.gpt import GPTProvider

        status, detail = await self.ask(GPTProvider)
        headers = {"Authorization": f"Bearer {self.s.openai_api_key}"}

        async def lookup(model: str) -> httpx.Response:
            return await self.get(f"https://api.openai.com/v1/models/{model}", headers=headers)

        problems = await self.model_problems(
            {"image": lookup, "voice": lookup, "captions": lookup},
            {"image": self.s.openai_image_model, "voice": self.s.openai_voice_model,
             "captions": self.s.openai_transcribe_model},
        )
        if problems:
            return FAIL, f"{detail}; " + "; ".join(problems)
        return status, f"{detail}; image, voice and caption models found"

    async def anthropic(self) -> tuple[str, str]:
        from app.llm.providers.text.claude import ClaudeProvider

        return await self.ask(ClaudeProvider)

    async def gemini(self) -> tuple[str, str]:
        from app.llm.providers.text.gemini import GeminiProvider

        status, detail = await self.ask(GeminiProvider)

        async def lookup(model: str) -> httpx.Response:
            return await self.get(f"https://generativelanguage.googleapis.com/v1beta/models/{model}",
                                  params={"key": self.s.gemini_api_key})

        problems = await self.model_problems({"image": lookup, "Veo": lookup},
                                             {"image": self.s.gemini_image_model, "Veo": self.s.veo_model})
        if problems:
            return FAIL, f"{detail}; " + "; ".join(problems)
        return status, f"{detail}; image model found" + ("; Veo model found" if self.s.veo_model else "")

    async def perplexity(self) -> tuple[str, str]:
        from app.llm.providers.text.perplexity import PerplexityProvider

        return await self.ask(PerplexityProvider)

    async def grok(self) -> tuple[str, str]:
        from app.llm.providers.text.grok import GrokProvider

        return await self.ask(GrokProvider, search={})  # no X search, so no per-post charge

    async def kling(self) -> tuple[str, str]:
        url = self.s.kling_base_url.rstrip("/") + "/tasks"
        response = await self.get(url, params={"task_ids": CHECK_CODE},
                                  headers={"Authorization": f"Bearer {self.s.kling_api_key}"})
        if response.status_code in (401, 403):
            return FAIL, f"key rejected (HTTP {response.status_code}): {message_of(response)}"
        if response.status_code >= 500:
            return UNSURE, f"Kling had a server error (HTTP {response.status_code}); try again later"
        return PASS, f"key accepted; model {self.s.kling_model}"

    async def runway(self) -> tuple[str, str]:
        from runwayml import AsyncRunwayML

        org = await AsyncRunwayML(api_key=self.s.runwayml_api_secret, timeout=30).organization.retrieve()
        return PASS, f"{org.credit_balance} credits left; model {self.s.runway_model}"

    # --- Media ---------------------------------------------------------------------------

    async def elevenlabs(self) -> tuple[str, str]:
        headers = {"xi-api-key": self.s.elevenlabs_api_key}
        response = await self.get("https://api.elevenlabs.io/v1/user", headers=headers)
        if response.status_code == 401 and "permission" in response.text.lower():
            return UNSURE, "key accepted, but it can't read the account (a restricted key). The voice may still work"
        if response.is_error:
            return FAIL, f"HTTP {response.status_code}: {message_of(response)}"
        sub = response.json().get("subscription") or {}
        left = (sub.get("character_limit") or 0) - (sub.get("character_count") or 0)
        detail = f"{left:,} characters left this month"
        if self.s.elevenlabs_voice_id:
            voice = await self.get(f"https://api.elevenlabs.io/v1/voices/{self.s.elevenlabs_voice_id}", headers=headers)
            if voice.is_error:
                return FAIL, f"{detail}; ELEVENLABS_VOICE_ID not found (HTTP {voice.status_code})"
            detail += f"; voice \"{voice.json().get('name', '?')}\" found"
        return PASS, detail

    async def heygen(self) -> tuple[str, str]:
        headers = {"x-api-key": self.s.heygen_api_key}
        response = await self.get("https://api.heygen.com/v3/users/me", headers=headers)
        if response.is_error:
            return FAIL, f"HTTP {response.status_code}: {message_of(response)}"
        user = response.json().get("data") or {}
        detail = heygen_balance(user)
        if not self.s.heygen_avatar_id:
            return UNSURE, f"{detail}; add HEYGEN_AVATAR_ID (a Variable) to use a presenter"
        look = await self.get(f"https://api.heygen.com/v3/avatars/looks/{self.s.heygen_avatar_id}", headers=headers)
        if look.is_error:
            return FAIL, f"{detail}; HEYGEN_AVATAR_ID not found (HTTP {look.status_code})"
        return PASS, f"{detail}; avatar \"{(look.json().get('data') or {}).get('name', '?')}\" found"

    async def sync(self) -> tuple[str, str]:
        response = await self.get("https://api.sync.so/v2/account", headers={"x-api-key": self.s.sync_api_key})
        if response.is_error:
            return FAIL, f"HTTP {response.status_code}: {message_of(response)}"
        account = response.json()
        plan = (account.get("plan") or {}).get("name") or account.get("billingModel") or "account"
        credits = (account.get("credits") or {}).get("available")
        free = ((account.get("freeAllowance") or {}).get("generations") or {}).get("remaining")
        extra = f"{credits} credits" if credits is not None else f"{free} free generations left" if free is not None else ""
        return PASS, f"plan {plan}" + (f", {extra}" if extra else "") + f"; model {self.s.sync_model}"

    async def pexels(self) -> tuple[str, str]:
        response = await self.get("https://api.pexels.com/videos/search", params={"query": "sunrise", "per_page": 1},
                                  headers={"Authorization": self.s.pexels_api_key})
        if response.is_error:
            return FAIL, f"HTTP {response.status_code}: {message_of(response)}"
        return PASS, f"search works ({response.json().get('total_results', 0):,} sunrise clips)"

    # --- Platforms -----------------------------------------------------------------------

    async def youtube_research(self) -> tuple[str, str]:
        response = await self.get("https://www.googleapis.com/youtube/v3/videos",
                                  params={"part": "id", "chart": "mostPopular", "maxResults": 1,
                                          "key": self.s.google_api_key})
        if response.is_error:
            text = message_of(response)
            if "not been used" in text or "disabled" in text:
                return FAIL, "turn on YouTube Data API v3 for this key's Google Cloud project"
            return FAIL, f"HTTP {response.status_code}: {text}"
        return PASS, "YouTube Data API works (used 1 quota unit)"

    async def google_login(self) -> tuple[str, str]:
        response = await self.http.post("https://oauth2.googleapis.com/token", data={
            "code": CHECK_CODE, "grant_type": "authorization_code",
            "client_id": self.s.google_client_id, "client_secret": self.s.google_client_secret,
            "redirect_uri": f"https://{self.domain}/api/integrations/youtube/callback",
        })
        error = response.json().get("error", "") if response.content else ""
        if error == "invalid_grant":
            return PASS, "client ID and secret accepted (used for YouTube posting and Search Console)"
        if error == "redirect_uri_mismatch":
            return UNSURE, f"ID and secret accepted, but add https://{self.domain}/api/integrations/youtube/callback as a redirect URI"
        if error in ("invalid_client", "unauthorized_client"):
            return FAIL, "Google rejected the client ID or secret"
        return UNSURE, f"Google answered: {error or response.status_code}"

    async def meta(self) -> tuple[str, str]:
        graph = f"https://graph.facebook.com/{self.s.meta_graph_version}"
        response = await self.get(f"{graph}/oauth/access_token", params={
            "client_id": self.s.meta_app_id, "client_secret": self.s.meta_app_secret, "grant_type": "client_credentials"})
        if response.is_error or "access_token" not in response.json():
            return FAIL, f"Meta rejected the app ID or secret: {message_of(response)}"
        app = await self.get(f"{graph}/{self.s.meta_app_id}",
                             params={"fields": "name", "access_token": response.json()["access_token"]})
        name = app.json().get("name") if app.is_success else None
        return PASS, "app ID and secret accepted" + (f' (app "{name}")' if name else "") + "; used for Facebook"

    async def instagram(self) -> tuple[str, str]:
        response = await self.http.post("https://api.instagram.com/oauth/access_token", data={
            "client_id": self.s.instagram_app_id, "client_secret": self.s.instagram_app_secret,
            "grant_type": "authorization_code", "code": CHECK_CODE,
            "redirect_uri": f"https://{self.domain}/api/integrations/instagram/callback",
        })
        text = message_of(response).lower()
        if "platform app" in text or "app id" in text or "client secret" in text or "app secret" in text:
            return FAIL, f"Instagram rejected the app ID or secret: {message_of(response)}"
        if "code" in text:
            return PASS, "app ID and secret accepted (Instagram only fully confirms them at a real login)"
        if "redirect" in text:
            return UNSURE, f"add https://{self.domain}/api/integrations/instagram/callback as a redirect URI"
        return UNSURE, f"Instagram answered: {message_of(response)}"

    async def tiktok(self) -> tuple[str, str]:
        response = await self.http.post("https://open.tiktokapis.com/v2/oauth/token/", data={
            "client_key": self.s.tiktok_client_key, "client_secret": self.s.tiktok_client_secret,
            "grant_type": "client_credentials"})
        body = response.json() if response.content else {}
        if "access_token" in body:
            return PASS, "client key and secret accepted"
        return FAIL, f"TikTok answered: {body.get('error') or response.status_code} {body.get('error_description', '')}".strip()

    async def reddit(self) -> tuple[str, str]:
        response = await self.http.post(
            "https://www.reddit.com/api/v1/access_token", data={"grant_type": "client_credentials"},
            auth=(self.s.reddit_client_id, self.s.reddit_client_secret),
            headers={"User-Agent": self.s.reddit_user_agent})
        if response.status_code == 401:
            return FAIL, "Reddit rejected the client ID or secret"
        try:
            body = response.json()
        except ValueError:
            body = {}
        if "access_token" in body:
            return PASS, "client ID and secret accepted"
        return UNSURE, (f"Reddit didn't answer normally (HTTP {response.status_code}); it often blocks GitHub's "
                        "machines, so check again from the server")

    async def meta_webhook(self) -> tuple[str, str]:
        challenge = "key-check-123"
        try:
            response = await self.get(f"https://{self.domain}/api/webhooks/meta", params={
                "hub.mode": "subscribe", "hub.verify_token": self.s.meta_webhook_verify_token, "hub.challenge": challenge})
        except httpx.HTTPError:
            return UNSURE, f"https://{self.domain} isn't reachable yet; deploy first, then check again"
        if response.status_code == 200 and response.text.strip() == challenge:
            return PASS, f"https://{self.domain} has the same token"
        if response.status_code == 403:
            return FAIL, "the live server has a different token: deploy again after changing it"
        return UNSURE, f"https://{self.domain} answered HTTP {response.status_code}; deploy first, then check again"

    # --- Deploy --------------------------------------------------------------------------

    async def deploy_settings(self) -> tuple[str, str]:
        if self.deploy_problems is None:
            return SKIP, "checked only in GitHub Actions (it reads your Secrets and Variables)"
        if self.deploy_problems:
            return FAIL, "; ".join(self.deploy_problems)
        return PASS, "JWT_SECRET, TOKEN_ENCRYPTION_KEY, POSTGRES_PASSWORD, ACME_EMAIL and S3_BUCKET are set and valid"

    async def deploy_ssh(self) -> tuple[str, str]:
        host, user = self.env["EC2_HOST"], self.env.get("EC2_USER") or "ubuntu"
        with tempfile.TemporaryDirectory() as tmp:
            key, known = Path(tmp) / "key", Path(tmp) / "known_hosts"
            key.write_text(self.env["EC2_SSH_KEY"].strip() + "\n")
            key.chmod(0o600)
            strict = "yes"
            if self.env.get("EC2_KNOWN_HOSTS"):
                known.write_text(self.env["EC2_KNOWN_HOSTS"].strip() + "\n")
            else:
                strict = "accept-new"
            command = ["ssh", "-i", str(key), "-o", "BatchMode=yes", "-o", "ConnectTimeout=15",
                       "-o", f"StrictHostKeyChecking={strict}", "-o", f"UserKnownHostsFile={known}",
                       f"{user}@{host}", "docker --version && test -w /opt/marketing-driver && echo app-folder-ok"]
            done = await asyncio.to_thread(subprocess.run, command, capture_output=True, text=True, timeout=45, check=False)
        output = (done.stdout + done.stderr).strip()
        if done.returncode == 0 and "app-folder-ok" in output:
            version = output.splitlines()[0]
            note = "" if self.env.get("EC2_KNOWN_HOSTS") else "; add EC2_KNOWN_HOSTS so the server's identity is checked"
            return PASS, f"logged in as {user}; {version}; /opt/marketing-driver is ready{note}"
        if "Docker version" in output:
            return FAIL, "logged in, but /opt/marketing-driver is missing or not writable: run setup-ec2.sh"
        if "Permission denied" in output:
            return FAIL, f"the server refused the deploy key: add deploy_key.pub to {user}'s ~/.ssh/authorized_keys"
        if "command not found" in output:
            return FAIL, "logged in, but Docker isn't installed: run setup-ec2.sh"
        return FAIL, output.splitlines()[-1] if output else f"ssh exited with {done.returncode}"

    # --- the list --------------------------------------------------------------------------

    def checks(self) -> list[Check]:
        return [
            Check("ai", "OpenAI (GPT, images, voice, captions)", ("OPENAI_API_KEY",), self.openai),
            Check("ai", "Anthropic (Claude)", ("ANTHROPIC_API_KEY",), self.anthropic),
            Check("ai", "Google (Gemini, images, Veo)", ("GEMINI_API_KEY",), self.gemini),
            Check("ai", "Perplexity", ("PERPLEXITY_API_KEY",), self.perplexity),
            Check("ai", "xAI (Grok)", ("XAI_API_KEY",), self.grok),
            Check("ai", "Kling (video)", ("KLING_API_KEY",), self.kling),
            Check("ai", "Runway (backup video)", ("RUNWAYML_API_SECRET",), self.runway),
            Check("media", "ElevenLabs (voice)", ("ELEVENLABS_API_KEY",), self.elevenlabs),
            Check("media", "HeyGen (AI presenter)", ("HEYGEN_API_KEY",), self.heygen),
            Check("media", "Sync (lip sync)", ("SYNC_API_KEY",), self.sync),
            Check("media", "Pexels (stock clips)", ("PEXELS_API_KEY",), self.pexels),
            Check("platforms", "YouTube research", ("GOOGLE_API_KEY",), self.youtube_research),
            Check("platforms", "Google login (YouTube, Search Console)", ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"), self.google_login),
            Check("platforms", "Meta app (Facebook)", ("META_APP_ID", "META_APP_SECRET"), self.meta),
            Check("platforms", "Instagram", ("INSTAGRAM_APP_ID", "INSTAGRAM_APP_SECRET"), self.instagram),
            Check("platforms", "TikTok", ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET"), self.tiktok),
            Check("platforms", "Reddit", ("REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"), self.reddit),
            Check("platforms", "Meta webhook token", ("META_WEBHOOK_VERIFY_TOKEN",), self.meta_webhook),
            Check("deploy", "Deploy settings", (), self.deploy_settings),
            Check("deploy", "SSH to the server", ("EC2_HOST", "EC2_SSH_KEY"), self.deploy_ssh),
        ]

    async def run(self, groups: tuple[str, ...]) -> list[Result]:
        selected = [c for c in self.checks() if c.group in groups]
        return list(await asyncio.gather(*(self.run_one(c) for c in selected)))

    async def run_one(self, check: Check) -> Result:
        missing = [k for k in check.keys if not self.value(k)]
        keys = ", ".join(check.keys) or "(several)"
        if missing:
            return Result(check.group, check.name, keys, SKIP, "add " + ", ".join(missing))
        try:
            status, detail = await asyncio.wait_for(check.run(), timeout=TIMEOUT_SECONDS)
        except TimeoutError:
            status, detail = UNSURE, f"no answer within {TIMEOUT_SECONDS} seconds"
        except Exception as exc:  # noqa: BLE001 - any error means this key failed; report it and go on
            status, detail = FAIL, short(str(exc) or type(exc).__name__)
        return Result(check.group, check.name, keys, status, detail)


def heygen_balance(user: dict[str, Any]) -> str:
    kind = user.get("billing_type")
    if kind == "wallet":
        wallet = user.get("wallet") or {}
        return f"balance {wallet.get('remaining_balance')} {wallet.get('currency', '')}".strip()
    if kind == "subscription":
        sub = user.get("subscription") or {}
        premium = ((sub.get("credits") or {}).get("premium_credits") or {}).get("remaining")
        return f"plan {sub.get('plan', '?')}" + (f", {premium} premium credits left" if premium is not None else "")
    if kind == "usage_based":
        usage = user.get("usage_based") or {}
        return f"usage-based, {usage.get('remaining_credits')} credits left"
    return "key accepted"


def message_of(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return short(response.text or str(response.status_code))
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            return short(str(error.get("message") or error))
        for key in ("error_message", "message", "detail", "error_description", "error"):
            if body.get(key):
                return short(str(body[key]))
    return short(json.dumps(body))


def short(text: str, limit: int = 220) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def redact(text: str, secrets: list[str]) -> str:
    for secret in secrets:
        if len(secret) >= 6:
            text = text.replace(secret, "***")
    return text


def load(only: str) -> tuple[Any, dict[str, str], list[str] | None, list[str]]:
    """Settings as the server would get them, the raw values, deploy problems, and every secret (for redaction)."""
    from app.core.config import Settings

    secrets_json = os.environ.get("SECRETS_JSON")
    if secrets_json:  # in GitHub Actions: the same values the deploy would write to the server's .env
        from write_env import build

        secrets = json.loads(secrets_json)
        variables = json.loads(os.environ.get("VARS_JSON") or "{}")
        values, problems = build([BACKEND / ".env.example"], [ROOT / "devops" / "env" / "production.env.example"],
                                 secrets, variables, {})
        os.environ.update(values)
        settings = Settings(_env_file=None)
        env = {**values, **{k: str(secrets.get(k) or variables.get(k) or "") for k in
                            ("EC2_HOST", "EC2_USER", "EC2_SSH_KEY", "EC2_KNOWN_HOSTS")}}
        hidden = [str(v) for v in secrets.values() if v]
        return settings, env, problems, hidden

    settings = Settings(_env_file=BACKEND / ".env")  # on your machine: backend/.env
    env = {k: os.environ.get(k, "") for k in ("EC2_HOST", "EC2_USER", "EC2_SSH_KEY", "EC2_KNOWN_HOSTS", "DOMAIN")}
    hidden = [str(v) for name, v in settings.model_dump().items()
              if isinstance(v, str) and v and any(w in name for w in ("key", "secret", "token", "password"))]
    return settings, env, None, hidden + [v for v in env.values() if v]


def render(results: list[Result], markdown: bool) -> str:
    if markdown:
        lines = ["## API key check", "", "| | Key | Result | Details |", "| --- | --- | --- | --- |"]
        lines += [f"| {ICON[r.status]} | **{r.name}**<br>`{r.keys}` | {r.status} | {r.detail.replace('|', '/')} |" for r in results]
    else:
        lines = [f"{ICON[r.status]} {r.status:<8} {r.name:<42} {r.detail}" for r in results]
    counts = {s: sum(r.status == s for r in results) for s in (PASS, FAIL, UNSURE, SKIP)}
    lines += ["", f"{counts[PASS]} work, {counts[FAIL]} failed, {counts[UNSURE]} to check, {counts[SKIP]} not set."]
    return "\n".join(lines)


async def main() -> int:
    parser = argparse.ArgumentParser(description="Test every AI and platform key with a small, safe request.")
    parser.add_argument("--only", choices=("all", *GROUPS), default="all")
    args = parser.parse_args()
    groups = GROUPS if args.only == "all" else (args.only,)

    settings, env, problems, hidden = load(args.only)
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as http:
        results = await KeyChecker(settings, env, problems, http).run(groups)
    results = [Result(r.group, r.name, r.keys, r.status, redact(r.detail, hidden)) for r in results]

    print(render(results, markdown=False))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:  # the table on the run's page in GitHub
        with Path(summary).open("a", encoding="utf-8") as handle:  # noqa: ASYNC230 - one small write at the end
            handle.write(render(results, markdown=True) + "\n")
    return 1 if any(r.status == FAIL for r in results) else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
