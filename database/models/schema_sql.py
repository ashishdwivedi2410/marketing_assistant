"""Writes database/schema/*.sql from the models, so the SQL files never drift from the code.

    python -m database.models.schema_sql          (from the repo root)

The SQL files are for reading and for DBAs; migrations (database/migrations) are
what actually change a database.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from database.models import Base

SCHEMA_DIR = Path(__file__).resolve().parents[1] / "schema"


def render() -> dict[str, str]:
    """{file name: SQL} for every schema file, tables in dependency order."""
    dialect = postgresql.dialect()
    files: dict[str, list[str]] = defaultdict(list)
    for table in Base.metadata.sorted_tables:
        name = table.info["schema_file"]
        parts = [f"-- {table.name}: {table.comment}" if table.comment else f"-- {table.name}"]
        parts.append(str(CreateTable(table).compile(dialect=dialect)).strip() + ";")
        for index in sorted(table.indexes, key=lambda i: i.name or ""):
            parts.append(str(CreateIndex(index).compile(dialect=dialect)).strip() + ";")
        files[f"{name}.sql"].append("\n\n".join(parts))
    header = "-- Generated from database/models by `python -m database.models.schema_sql`. Don't edit by hand.\n\n"
    return {name: header + "\n\n".join(blocks) + "\n" for name, blocks in sorted(files.items())}


def write() -> list[Path]:
    SCHEMA_DIR.mkdir(exist_ok=True)
    written = []
    for name, sql in render().items():
        path = SCHEMA_DIR / name
        path.write_text(sql, encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    for path in write():
        print(f"wrote {path.relative_to(SCHEMA_DIR.parent.parent)}")
