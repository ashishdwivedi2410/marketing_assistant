"""Alembic runs this for every migration command. It reads DATABASE_URL and the models."""

import asyncio
import os

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from database.models import Base

DEFAULT_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/marketing_driver"
target_metadata = Base.metadata


def database_url() -> str:
    return context.get_x_argument(as_dictionary=True).get("url") or os.environ.get("DATABASE_URL", DEFAULT_URL)


def run_offline() -> None:
    """`alembic upgrade head --sql`: print the SQL instead of running it."""
    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


def _run(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    engine = create_async_engine(database_url())
    async with engine.connect() as connection:
        await connection.run_sync(_run)
    await engine.dispose()


if context.is_offline_mode():
    run_offline()
else:
    asyncio.run(run_online())
