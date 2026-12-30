"""Test setup: puts ai-agents and backend on the path, and provides fake models and tools."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT.parent / "backend"
for path in (str(BACKEND), str(ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from fakes import FakeLLM, FakeTools  # noqa: E402,F401

from core.base_agent import AgentContext  # noqa: E402
from core.registry import load_agents  # noqa: E402


@pytest.fixture(scope="session")
def agents():
    return load_agents()


@pytest.fixture
def make_ctx(tmp_path):
    def build(state: dict[str, Any] | None = None, *, llm: FakeLLM | None = None, integrations: dict | None = None,
              job: dict | None = None) -> AgentContext:
        return AgentContext(
            job=job or {"id": "job1", "workspace_id": "ws1", "platforms": ["youtube"], "topic": None},
            state=dict(state or {}),
            llm=llm or FakeLLM(),
            tools=FakeTools(tmp_path, integrations),
            settings={"poll_seconds": 0},
        )

    return build
