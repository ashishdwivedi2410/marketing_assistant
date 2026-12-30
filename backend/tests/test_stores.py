"""Both stores behave the same. Runs on memory and SQLite always, and on Postgres when
TEST_DATABASE_URL is set, e.g.  postgresql+asyncpg://postgres:postgres@localhost:5432/marketing_driver_test
"""

import os
import subprocess
import sys
import time

import pytest
from app.services.sql_store import REPO_ROOT, SqlStore
from app.services.store import MemoryStore

POSTGRES_URL = os.environ.get("TEST_DATABASE_URL")
BACKENDS = ["memory", "sqlite"] + (["postgres"] if POSTGRES_URL else [])


@pytest.fixture(params=BACKENDS)
async def store(request, tmp_path):
    if request.param == "memory":
        yield MemoryStore()
        return
    url = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}" if request.param == "sqlite" else POSTGRES_URL
    sql = SqlStore(url)
    if request.param == "postgres":
        from database.models import Base

        async with sql.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    await sql.create_tables()
    yield sql
    await sql.close()


async def make_user(store, email="a@example.com"):
    return await store.create_user(email, "hash", "Asha")


async def test_users_and_workspaces(store):
    user = await make_user(store)
    assert user["id"].startswith("usr_") and user["workspace_id"].startswith("ws_")
    with pytest.raises(ValueError, match="already exists"):
        await make_user(store)
    assert (await store.get_user(user["id"]))["email"] == "a@example.com"
    assert (await store.get_user_by_email("a@example.com"))["id"] == user["id"]
    assert await store.get_user("usr_missing") is None


async def test_agent_model_settings(store):
    ws = (await make_user(store))["workspace_id"]
    await store.set_agent_llm(ws, "writer_agent", {"provider": "gemini", "model": "m1"})
    await store.set_agent_llm(ws, "writer_agent", {"provider": "gpt", "temperature": 0.4})
    assert await store.get_agent_llm(ws, "writer_agent") == {"provider": "gpt", "fallback": None, "model": None, "temperature": 0.4}
    assert list(await store.list_agent_llm(ws)) == ["writer_agent"]
    await store.delete_agent_llm(ws, "writer_agent")
    assert await store.get_agent_llm(ws, "writer_agent") is None


async def test_model_usage(store):
    ws = (await make_user(store))["workspace_id"]
    await store.add_usage({"at": time.time(), "workspace_id": ws, "agent": "writer_agent", "kind": "text", "provider": "claude",
                           "model": "m", "input_tokens": 10, "output_tokens": 5, "units": {}, "cost_usd": 0.0123, "ok": True,
                           "error": None, "latency_ms": 900})
    rows = await store.list_usage(ws)
    assert rows[0]["input_tokens"] == 10 and rows[0]["cost_usd"] == pytest.approx(0.0123) and rows[0]["ok"] is True


async def test_jobs(store):
    user = await make_user(store)
    ws, now = user["workspace_id"], time.time()
    for i, status in enumerate(["queued", "awaiting_approval"]):
        await store.create_job({"id": f"job_{i}", "workspace_id": ws, "created_by": user["id"], "topic": "abs",
                                "platforms": ["youtube"], "status": status, "state": {"niche": "fit"}, "history": [],
                                "created_at": now + i, "updated_at": now + i})
    assert [j["id"] for j in await store.list_jobs(ws)] == ["job_1", "job_0"]  # newest first
    assert [j["id"] for j in await store.list_jobs(ws, status="awaiting_approval")] == ["job_1"]

    updated = await store.update_job("job_0", status="running", state={"topic_pick": "x"}, history=[{"status": "running"}])
    assert updated["state"] == {"niche": "fit", "topic_pick": "x"}  # merged, not replaced
    assert updated["status"] == "running" and updated["updated_at"] >= now
    assert (await store.get_job("job_0"))["history"] == [{"status": "running"}]
    with pytest.raises(KeyError):
        await store.update_job("job_missing", status="x")


async def test_connected_accounts(store):
    ws = (await make_user(store))["workspace_id"]
    await store.save_token(ws, "social.youtube", {"secret": "enc1", "account_name": "Chan", "connected_at": time.time()})
    await store.save_token(ws, "social.youtube", {"secret": "enc2", "account_name": "Chan 2", "connected_at": time.time()})
    assert (await store.get_token(ws, "social.youtube"))["secret"] == "enc2"
    assert list(await store.list_tokens(ws)) == ["social.youtube"]
    await store.delete_token(ws, "social.youtube")
    assert await store.get_token(ws, "social.youtube") is None


async def test_oauth_state_is_single_use_and_expires(store):
    ws = (await make_user(store))["workspace_id"]
    await store.save_oauth_state("s1", {"workspace_id": ws, "integration": "social.tiktok"})
    assert (await store.pop_oauth_state("s1"))["integration"] == "social.tiktok"
    assert await store.pop_oauth_state("s1") is None
    await store.save_oauth_state("s2", {"workspace_id": ws, "integration": "social.tiktok"})
    assert await store.pop_oauth_state("s2", max_age_seconds=-1) is None


async def test_metrics_runs_research_events(store):
    user = await make_user(store)
    ws = user["workspace_id"]
    await store.create_job({"id": "job_1", "workspace_id": ws, "platforms": [], "status": "queued", "state": {}, "history": [],
                            "created_at": time.time(), "updated_at": time.time()})
    posted = 1767000000.0
    await store.add_metrics({"workspace_id": ws, "job_id": "job_1", "platform": "youtube", "post_id": "v1",
                             "posted_at": posted, "metrics": {"views": 10}, "at": time.time()})
    metrics = await store.list_metrics(ws)
    assert metrics[0]["metrics"] == {"views": 10} and metrics[0]["posted_at"] == pytest.approx(posted)

    await store.add_agent_runs("job_1", [{"agent": "trends_agent", "ok": True, "seconds": 1.5, "at": time.time()},
                                         {"agent": "writer_agent", "ok": False, "error": "boom", "at": time.time() + 1}])
    runs = await store.list_agent_runs("job_1")
    assert [(r["agent"], r["ok"]) for r in runs] == [("trends_agent", True), ("writer_agent", False)]

    await store.add_research_snapshot(ws, "job_1", "trend_candidates", {"topics": [{"topic": "abs"}]})
    assert (await store.list_research(ws, "trend_candidates"))[0]["data"]["topics"][0]["topic"] == "abs"
    await store.add_event("meta", {"object": "instagram"})


def test_schema_sql_files_match_the_models():
    from database.models.schema_sql import SCHEMA_DIR, render

    for name, sql in render().items():
        assert (SCHEMA_DIR / name).read_text() == sql, f"{name} is out of date: run python -m database.models.schema_sql"
    assert len(render()) == 8


@pytest.mark.skipif(not POSTGRES_URL, reason="needs TEST_DATABASE_URL")
async def test_migrations_build_the_same_schema_as_the_models():
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(POSTGRES_URL)
    async with engine.begin() as conn:  # start from an empty database
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    await engine.dispose()

    def alembic(*args):
        env = {**os.environ, "DATABASE_URL": POSTGRES_URL}
        return subprocess.run([sys.executable, "-m", "alembic", *args], cwd=REPO_ROOT / "database",
                              env=env, capture_output=True, text=True)

    assert alembic("upgrade", "head").returncode == 0
    check = alembic("check")  # fails if the models and the migrations disagree
    assert check.returncode == 0, check.stdout + check.stderr
    assert alembic("downgrade", "base").returncode == 0
