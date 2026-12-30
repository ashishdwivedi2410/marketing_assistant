"""Shared test setup: settings without a .env file, fake model providers, a logged-in client."""

from __future__ import annotations

import asyncio
import time
from typing import Any

import pytest
from app.core.config import Settings
from app.llm.base import ProviderError, TextProvider, TextRequest, TextResult, Usage
from app.main import create_app
from app.services.container import build_services
from fastapi.testclient import TestClient


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "jwt_secret": "test-secret-that-is-at-least-32-characters-long",
        "internal_api_key": "internal-test-key",
        "google_client_id": "google-id",
        "google_client_secret": "google-secret",
        "instagram_app_id": "ig-id",
        "instagram_app_secret": "ig-secret",
        "tiktok_client_key": "tt-key",
        "tiktok_client_secret": "tt-secret",
        "reddit_client_id": "rd-id",
        "reddit_client_secret": "rd-secret",
        "meta_webhook_verify_token": "verify-me",
        "ai_agents_path": "/nonexistent/ai-agents",
        "public_base_url": "http://api.test",
        "frontend_url": "http://app.test",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


class FakeText(TextProvider):
    """A text provider that answers instantly, fails on demand, and remembers its calls."""

    def __init__(self, settings: Settings, name: str, *, fail: bool = False, configured: bool = True, delay: float = 0):
        super().__init__(settings)
        self.name = name
        self.display_name = f"Fake {name}"
        self.fail = fail
        self.configured = configured
        self.delay = delay
        self.calls: list[TextRequest] = []

    def is_configured(self) -> bool:
        return self.configured

    @property
    def default_model(self) -> str:
        return f"{self.name}-default"

    async def generate(self, request: TextRequest) -> TextResult:
        self.calls.append(request)
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.fail:
            raise ProviderError(self.name, "boom")
        return TextResult(text=f"answer from {self.name}", provider=self.name,
                          model=self.resolve_model(request.model), usage=Usage(10, 5))


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def services(settings: Settings):
    return build_services(settings)


@pytest.fixture
def app(settings: Settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth(client) -> dict[str, Any]:
    response = client.post("/api/auth/register", json={"email": "owner@example.com", "password": "password123", "name": "Owner"})
    assert response.status_code == 201, response.text
    body = response.json()
    return {"headers": {"Authorization": f"Bearer {body['access_token']}"}, "user": body["user"]}


def wait_for(fn, timeout: float = 3.0, interval: float = 0.05):
    """Poll fn() until it returns something truthy (background jobs run asynchronously)."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        value = fn()
        if value:
            return value
        time.sleep(interval)
    raise AssertionError("condition not met in time")
