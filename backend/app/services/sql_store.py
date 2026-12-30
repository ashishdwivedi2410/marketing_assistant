"""The Postgres store (STORE_BACKEND=postgres). Same methods as MemoryStore, backed by database/models.

Tables are created by migrations: `cd database && alembic upgrade head`.
Works with any SQLAlchemy async URL; tests also run it on SQLite.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

REPO_ROOT = Path(__file__).resolve().parents[3]  # backend/app/services -> repo root (holds database/)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.services.store import new_id  # noqa: E402
from database.models import (  # noqa: E402
    AgentRun,
    AgentSetting,
    Base,
    ConnectedAccount,
    Job,
    LlmUsage,
    OAuthState,
    PostMetric,
    ResearchSnapshot,
    User,
    WebhookEvent,
    Workspace,
)


def to_dt(ts: float | None) -> datetime | None:
    return datetime.fromtimestamp(ts, tz=timezone.utc) if ts is not None else None


def to_ts(dt: datetime | None) -> float | None:
    if dt is None:
        return None
    if dt.tzinfo is None:  # SQLite drops the time zone; values are stored as UTC
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


class SqlStore:
    def __init__(self, database_url: str):
        self.engine = create_async_engine(database_url, pool_pre_ping=True)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)

    async def create_tables(self) -> None:
        """For tests and quick local setups; use migrations everywhere else."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def close(self) -> None:
        await self.engine.dispose()

    def _session(self) -> AsyncSession:
        return self.sessions()

    # --- users -----------------------------------------------------------

    @staticmethod
    def _user(u: User) -> dict[str, Any]:
        return {"id": u.id, "email": u.email, "name": u.name, "password_hash": u.password_hash,
                "workspace_id": u.workspace_id, "created_at": to_ts(u.created_at)}

    async def create_user(self, email: str, password_hash: str, name: str) -> dict[str, Any]:
        try:
            async with self._session() as s, s.begin():
                if await s.scalar(select(User.id).where(User.email == email)):
                    raise ValueError("An account with this email already exists")
                workspace = Workspace(id=new_id("ws"), name=f"{name}'s workspace")
                s.add(workspace)
                await s.flush()
                user = User(id=new_id("usr"), email=email, name=name, password_hash=password_hash, workspace_id=workspace.id)
                s.add(user)
                await s.flush()
                return self._user(user)
        except IntegrityError as exc:  # two sign-ups with the same email at once
            raise ValueError("An account with this email already exists") from exc

    async def get_user(self, user_id: str) -> dict[str, Any] | None:
        async with self._session() as s:
            user = await s.get(User, user_id)
            return self._user(user) if user else None

    async def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        async with self._session() as s:
            user = await s.scalar(select(User).where(User.email == email))
            return self._user(user) if user else None

    # --- per-agent model choice -----------------------------------------

    @staticmethod
    def _choice(row: AgentSetting) -> dict[str, Any]:
        return {"provider": row.provider, "fallback": row.fallback, "model": row.model, "temperature": row.temperature}

    async def get_agent_llm(self, workspace_id: str, agent: str) -> dict[str, Any] | None:
        async with self._session() as s:
            row = await s.get(AgentSetting, (workspace_id, agent))
            return self._choice(row) if row else None

    async def set_agent_llm(self, workspace_id: str, agent: str, choice: dict[str, Any]) -> None:
        async with self._session() as s, s.begin():
            row = await s.get(AgentSetting, (workspace_id, agent)) or AgentSetting(workspace_id=workspace_id, agent=agent)
            for field in ("provider", "fallback", "model", "temperature"):
                setattr(row, field, choice.get(field))
            row.updated_at = datetime.now(timezone.utc)
            s.add(row)

    async def delete_agent_llm(self, workspace_id: str, agent: str) -> None:
        async with self._session() as s, s.begin():
            await s.execute(delete(AgentSetting).where(AgentSetting.workspace_id == workspace_id, AgentSetting.agent == agent))

    async def list_agent_llm(self, workspace_id: str) -> dict[str, dict[str, Any]]:
        async with self._session() as s:
            rows = await s.scalars(select(AgentSetting).where(AgentSetting.workspace_id == workspace_id))
            return {r.agent: self._choice(r) for r in rows}

    # --- model usage -----------------------------------------------------

    async def add_usage(self, row: dict[str, Any]) -> None:
        async with self._session() as s, s.begin():
            s.add(LlmUsage(
                workspace_id=row.get("workspace_id"), agent=row["agent"], kind=row["kind"], provider=row["provider"],
                model=row["model"] or "", input_tokens=row.get("input_tokens", 0), output_tokens=row.get("output_tokens", 0),
                units=row.get("units") or {}, cost_usd=Decimal(str(row["cost_usd"])) if row.get("cost_usd") is not None else None,
                ok=row.get("ok", True), error=row.get("error"), latency_ms=row.get("latency_ms"), at=to_dt(row.get("at")),
            ))

    async def list_usage(self, workspace_id: str) -> list[dict[str, Any]]:
        async with self._session() as s:
            rows = await s.scalars(select(LlmUsage).where(LlmUsage.workspace_id == workspace_id).order_by(LlmUsage.at))
            return [{"at": to_ts(r.at), "workspace_id": r.workspace_id, "agent": r.agent, "kind": r.kind, "provider": r.provider,
                     "model": r.model, "input_tokens": r.input_tokens, "output_tokens": r.output_tokens, "units": r.units,
                     "cost_usd": float(r.cost_usd) if r.cost_usd is not None else None, "ok": r.ok, "error": r.error,
                     "latency_ms": r.latency_ms} for r in rows]

    # --- pipeline jobs ---------------------------------------------------

    @staticmethod
    def _job(j: Job) -> dict[str, Any]:
        return {"id": j.id, "workspace_id": j.workspace_id, "created_by": j.created_by, "topic": j.topic,
                "platforms": list(j.platforms or []), "status": j.status, "state": dict(j.state or {}),
                "history": list(j.history or []), "created_at": to_ts(j.created_at), "updated_at": to_ts(j.updated_at)}

    async def create_job(self, job: dict[str, Any]) -> dict[str, Any]:
        async with self._session() as s, s.begin():
            row = Job(id=job["id"], workspace_id=job["workspace_id"], created_by=job.get("created_by"), topic=job.get("topic"),
                      platforms=job.get("platforms", []), status=job.get("status", "queued"), state=job.get("state", {}),
                      history=job.get("history", []), created_at=to_dt(job.get("created_at")) or datetime.now(timezone.utc),
                      updated_at=to_dt(job.get("updated_at")) or datetime.now(timezone.utc))
            s.add(row)
            await s.flush()
            return self._job(row)

    async def get_job(self, job_id: str) -> dict[str, Any] | None:
        async with self._session() as s:
            row = await s.get(Job, job_id)
            return self._job(row) if row else None

    async def list_jobs(self, workspace_id: str, status: str | None = None) -> list[dict[str, Any]]:
        async with self._session() as s:
            query = select(Job).where(Job.workspace_id == workspace_id)
            if status is not None:
                query = query.where(Job.status == status)
            return [self._job(j) for j in await s.scalars(query.order_by(Job.created_at.desc()))]

    async def update_job(self, job_id: str, **fields: Any) -> dict[str, Any]:
        async with self._session() as s, s.begin():
            row = await s.get(Job, job_id, with_for_update=True)  # one writer at a time per job
            if row is None:
                raise KeyError(job_id)
            if "state" in fields:
                row.state = {**(row.state or {}), **fields.pop("state")}  # merge, like MemoryStore
            for key, value in fields.items():
                setattr(row, key, value)
            row.updated_at = datetime.now(timezone.utc)
            await s.flush()
            return self._job(row)

    # --- connected accounts ----------------------------------------------

    async def save_token(self, workspace_id: str, integration: str, record: dict[str, Any]) -> None:
        async with self._session() as s, s.begin():
            row = await s.get(ConnectedAccount, (workspace_id, integration)) or ConnectedAccount(
                workspace_id=workspace_id, integration=integration)
            row.secret = record["secret"]
            row.account_name = record.get("account_name")
            row.connected_at = to_dt(record.get("connected_at")) or datetime.now(timezone.utc)
            s.add(row)

    @staticmethod
    def _token(row: ConnectedAccount) -> dict[str, Any]:
        return {"secret": row.secret, "account_name": row.account_name, "connected_at": to_ts(row.connected_at)}

    async def get_token(self, workspace_id: str, integration: str) -> dict[str, Any] | None:
        async with self._session() as s:
            row = await s.get(ConnectedAccount, (workspace_id, integration))
            return self._token(row) if row else None

    async def delete_token(self, workspace_id: str, integration: str) -> None:
        async with self._session() as s, s.begin():
            await s.execute(delete(ConnectedAccount).where(
                ConnectedAccount.workspace_id == workspace_id, ConnectedAccount.integration == integration))

    async def list_tokens(self, workspace_id: str) -> dict[str, dict[str, Any]]:
        async with self._session() as s:
            rows = await s.scalars(select(ConnectedAccount).where(ConnectedAccount.workspace_id == workspace_id))
            return {r.integration: self._token(r) for r in rows}

    # --- OAuth state -------------------------------------------------------

    async def save_oauth_state(self, state: str, data: dict[str, Any]) -> None:
        async with self._session() as s, s.begin():
            s.add(OAuthState(state=state, workspace_id=data["workspace_id"], integration=data["integration"]))

    async def pop_oauth_state(self, state: str, max_age_seconds: int = 900) -> dict[str, Any] | None:
        async with self._session() as s, s.begin():
            row = await s.get(OAuthState, state)
            if row is None:
                return None
            data = {"workspace_id": row.workspace_id, "integration": row.integration, "created_at": to_ts(row.created_at)}
            await s.delete(row)
        if datetime.now(timezone.utc).timestamp() - data["created_at"] > max_age_seconds:
            return None
        return data

    # --- webhooks, metrics, agent runs, research ----------------------------

    async def add_event(self, provider: str, payload: Any) -> None:
        async with self._session() as s, s.begin():
            s.add(WebhookEvent(provider=provider, payload=payload))

    async def add_metrics(self, row: dict[str, Any]) -> None:
        async with self._session() as s, s.begin():
            s.add(PostMetric(workspace_id=row["workspace_id"], job_id=row.get("job_id"), platform=row["platform"],
                             post_id=str(row["post_id"]), posted_at=to_dt(row.get("posted_at")), metrics=row.get("metrics") or {},
                             pulled_at=to_dt(row.get("at")) or datetime.now(timezone.utc)))

    async def list_metrics(self, workspace_id: str) -> list[dict[str, Any]]:
        async with self._session() as s:
            rows = await s.scalars(select(PostMetric).where(PostMetric.workspace_id == workspace_id).order_by(PostMetric.pulled_at))
            return [{"workspace_id": r.workspace_id, "job_id": r.job_id, "platform": r.platform, "post_id": r.post_id,
                     "posted_at": to_ts(r.posted_at), "metrics": r.metrics, "at": to_ts(r.pulled_at)} for r in rows]

    async def add_agent_runs(self, job_id: str, runs: list[dict[str, Any]]) -> None:
        if not runs:
            return
        async with self._session() as s, s.begin():
            s.add_all(AgentRun(job_id=job_id, agent=r["agent"], ok=bool(r.get("ok")), seconds=r.get("seconds"),
                               error=r.get("error"), note=r.get("note"), started_at=to_dt(r.get("at"))) for r in runs)

    async def list_agent_runs(self, job_id: str) -> list[dict[str, Any]]:
        async with self._session() as s:
            rows = await s.scalars(select(AgentRun).where(AgentRun.job_id == job_id).order_by(AgentRun.started_at, AgentRun.id))
            return [{"agent": r.agent, "ok": r.ok, "seconds": r.seconds, "error": r.error, "note": r.note,
                     "at": to_ts(r.started_at)} for r in rows]

    async def add_research_snapshot(self, workspace_id: str, job_id: str | None, kind: str, data: Any) -> None:
        async with self._session() as s, s.begin():
            s.add(ResearchSnapshot(workspace_id=workspace_id, job_id=job_id, kind=kind, data=data))

    async def list_research(self, workspace_id: str, kind: str | None = None) -> list[dict[str, Any]]:
        async with self._session() as s:
            query = select(ResearchSnapshot).where(ResearchSnapshot.workspace_id == workspace_id)
            if kind:
                query = query.where(ResearchSnapshot.kind == kind)
            rows = await s.scalars(query.order_by(ResearchSnapshot.taken_at))
            return [{"job_id": r.job_id, "kind": r.kind, "data": r.data, "at": to_ts(r.taken_at)} for r in rows]
