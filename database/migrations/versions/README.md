# versions

One file per migration, applied in order by `alembic upgrade head`.

| File | What it does |
| --- | --- |
| `0001_initial_schema.py` | Creates all 11 tables, their indexes and foreign keys (generated from the models, checked against Postgres 16) |

New migrations are created with `alembic revision --autogenerate -m "..."` from the `database/` folder.
