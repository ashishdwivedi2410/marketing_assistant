# migrations

Alembic migrations: the steps that create and change the tables in a real database.

| File | What it does |
| --- | --- |
| `env.py` | Connects with `DATABASE_URL` (asyncpg) and compares against `database.models` |
| `script.py.mako` | Template for new migration files |
| `versions/` | The migrations, applied in order |
| `../alembic.ini` | Alembic settings |

Run from the `database/` folder, with `DATABASE_URL` set:

```bash
alembic upgrade head                               # apply everything
alembic revision --autogenerate -m "add x to jobs" # after editing a model; then read the new file
alembic downgrade -1                               # undo the last migration
alembic upgrade head --sql                         # print the SQL instead of running it
alembic check                                      # fails if models and migrations disagree
```

Autogenerate misses some changes (renamed columns look like drop + add, for example), so always read a new migration before applying it. Never edit a migration that has already run on a shared database; add a new one.
