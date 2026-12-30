"""Creates a demo user and workspace so you can log in right after setting up.

    # from the repo root, after `alembic upgrade head`
    DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/marketing_driver python -m database.seeds.seed

SEED_EMAIL (default demo@example.com) and SEED_PASSWORD (default: a random one,
printed once) change the login. Running it twice does nothing the second time.
"""

from __future__ import annotations

import asyncio
import os
import secrets
import uuid

import bcrypt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from database.models import User, Workspace

DEFAULT_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/marketing_driver"


async def seed(database_url: str, email: str, password: str | None) -> str:
    engine = create_async_engine(database_url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with sessions() as session, session.begin():
            if await session.scalar(select(User.id).where(User.email == email)):
                return f"{email} already exists; nothing to do"
            password = password or secrets.token_urlsafe(12)
            workspace = Workspace(id=f"ws_{uuid.uuid4().hex[:16]}", name="Demo workspace")
            session.add(workspace)
            await session.flush()
            session.add(User(
                id=f"usr_{uuid.uuid4().hex[:16]}", email=email, name="Demo",
                password_hash=bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
                workspace_id=workspace.id,
            ))
        return f"Created {email} with password: {password}"
    finally:
        await engine.dispose()


if __name__ == "__main__":
    message = asyncio.run(seed(
        os.environ.get("DATABASE_URL", DEFAULT_URL),
        os.environ.get("SEED_EMAIL", "demo@example.com").lower(),
        os.environ.get("SEED_PASSWORD"),
    ))
    print(message)
