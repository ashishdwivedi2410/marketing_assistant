"""Where the backend keeps its data. Two stores with the same methods:

  STORE_BACKEND=memory    MemoryStore (this file): no setup, one process, wiped on restart.
                          Good for trying things and for tests.
  STORE_BACKEND=postgres  SqlStore (sql_store.py): the tables in database/models.
                          Use this for real use and whenever the worker runs separately.
"""

from __future__ import annotations

import asyncio
import copy
import time
import uuid
from typing import Any

from app.core.config import Settings


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


class MemoryStore:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self.users: dict[str, dict[str, Any]] = {}
        self.agent_llm: dict[tuple[str, str], dict[str, Any]] = {}
        self.usage: list[dict[str, Any]] = []
        self.jobs: dict[str, dict[str, Any]] = {}
        self.tokens: dict[tuple[str, str], dict[str, Any]] = {}
        self.oauth_states: dict[str, dict[str, Any]] = {}
        self.events: list[dict[str, Any]] = []
        self.metrics: list[dict[str, Any]] = []
        self.agent_runs: list[dict[str, Any]] = []
        self.research: list[dict[str, Any]] = []

    # --- users -----------------------------------------------------------

    async def create_user(self, email: str, password_hash: str, name: str) -> dict[str, Any]:
        async with self._lock:
            if any(u["email"] == email for u in self.users.values()):
                raise ValueError("An account with this email already exists")
            user = {
                "id": new_id("usr"),
                "email": email,
                "name": name,
                "password_hash": password_hash,
                "workspace_id": new_id("ws"),
                "created_at": time.time(),
            }
            self.users[user["id"]] = user
            return copy.deepcopy(user)

    async def get_user(self, user_id: str) -> dict[str, Any] | None:
        user = self.users.get(user_id)
        return copy.deepcopy(user) if user else None

    async def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        return next((copy.deepcopy(u) for u in self.users.values() if u["email"] == email), None)

    # --- per-agent model choice -----------------------------------------

    async def get_agent_llm(self, workspace_id: str, agent: str) -> dict[str, Any] | None:
        value = self.agent_llm.get((workspace_id, agent))
        return dict(value) if value else None

    async def set_agent_llm(self, workspace_id: str, agent: str, choice: dict[str, Any]) -> None:
        self.agent_llm[(workspace_id, agent)] = {k: choice.get(k) for k in ("provider", "fallback", "model", "temperature")}

    async def delete_agent_llm(self, workspace_id: str, agent: str) -> None:
        self.agent_llm.pop((workspace_id, agent), None)

    async def list_agent_llm(self, workspace_id: str) -> dict[str, dict[str, Any]]:
        return {agent: dict(v) for (ws, agent), v in self.agent_llm.items() if ws == workspace_id}

    # --- model usage -----------------------------------------------------

    async def add_usage(self, row: dict[str, Any]) -> None:
        self.usage.append(dict(row))

    async def list_usage(self, workspace_id: str) -> list[dict[str, Any]]:
        return [dict(r) for r in self.usage if r.get("workspace_id") == workspace_id]

    # --- pipeline jobs ---------------------------------------------------

    async def create_job(self, job: dict[str, Any]) -> dict[str, Any]:
        self.jobs[job["id"]] = copy.deepcopy(job)
        return copy.deepcopy(job)

    async def get_job(self, job_id: str) -> dict[str, Any] | None:
        job = self.jobs.get(job_id)
        return copy.deepcopy(job) if job else None

    async def list_jobs(self, workspace_id: str, status: str | None = None) -> list[dict[str, Any]]:
        jobs = [j for j in self.jobs.values() if j["workspace_id"] == workspace_id and (status is None or j["status"] == status)]
        return [copy.deepcopy(j) for j in sorted(jobs, key=lambda j: j["created_at"], reverse=True)]

    async def update_job(self, job_id: str, **fields: Any) -> dict[str, Any]:
        async with self._lock:
            job = self.jobs[job_id]
            if "state" in fields:
                job["state"].update(fields.pop("state"))
            job.update(fields)
            job["updated_at"] = time.time()
            return copy.deepcopy(job)

    # --- connected accounts (tokens are encrypted before they get here) --

    async def save_token(self, workspace_id: str, integration: str, record: dict[str, Any]) -> None:
        self.tokens[(workspace_id, integration)] = dict(record)

    async def get_token(self, workspace_id: str, integration: str) -> dict[str, Any] | None:
        value = self.tokens.get((workspace_id, integration))
        return dict(value) if value else None

    async def delete_token(self, workspace_id: str, integration: str) -> None:
        self.tokens.pop((workspace_id, integration), None)

    async def list_tokens(self, workspace_id: str) -> dict[str, dict[str, Any]]:
        return {name: dict(v) for (ws, name), v in self.tokens.items() if ws == workspace_id}

    # --- OAuth state (links a login redirect back to the workspace) ------

    async def save_oauth_state(self, state: str, data: dict[str, Any]) -> None:
        self.oauth_states[state] = {**data, "created_at": time.time()}

    async def pop_oauth_state(self, state: str, max_age_seconds: int = 900) -> dict[str, Any] | None:
        data = self.oauth_states.pop(state, None)
        if data and time.time() - data["created_at"] > max_age_seconds:
            return None
        return data

    # --- webhooks and metrics -------------------------------------------

    async def add_event(self, provider: str, payload: Any) -> None:
        self.events.append({"provider": provider, "payload": payload, "at": time.time()})

    async def add_metrics(self, row: dict[str, Any]) -> None:
        self.metrics.append(dict(row))

    async def list_metrics(self, workspace_id: str) -> list[dict[str, Any]]:
        return [dict(m) for m in self.metrics if m.get("workspace_id") == workspace_id]

    # --- agent runs and research snapshots ------------------------------

    async def add_agent_runs(self, job_id: str, runs: list[dict[str, Any]]) -> None:
        self.agent_runs.extend({**r, "job_id": job_id} for r in runs)

    async def list_agent_runs(self, job_id: str) -> list[dict[str, Any]]:
        return [{k: v for k, v in r.items() if k != "job_id"} for r in self.agent_runs if r["job_id"] == job_id]

    async def add_research_snapshot(self, workspace_id: str, job_id: str | None, kind: str, data: Any) -> None:
        self.research.append({"workspace_id": workspace_id, "job_id": job_id, "kind": kind, "data": copy.deepcopy(data), "at": time.time()})

    async def list_research(self, workspace_id: str, kind: str | None = None) -> list[dict[str, Any]]:
        return [{k: v for k, v in r.items() if k != "workspace_id"} for r in self.research
                if r["workspace_id"] == workspace_id and (kind is None or r["kind"] == kind)]

    async def close(self) -> None:
        pass


def create_store(settings: Settings) -> Any:
    if settings.store_backend == "memory":
        return MemoryStore()
    if settings.store_backend == "postgres":
        from app.services.sql_store import SqlStore

        return SqlStore(settings.database_url)
    raise ValueError(f"Unknown STORE_BACKEND '{settings.store_backend}': use memory or postgres")
