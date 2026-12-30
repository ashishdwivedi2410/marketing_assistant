# seeds

| File | What it does |
| --- | --- |
| `seed.py` | Creates a demo workspace and a demo login |

Run it from the repo root after `alembic upgrade head`:

```bash
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/marketing_driver python -m database.seeds.seed
```

- `SEED_EMAIL` sets the email (default `demo@example.com`).
- `SEED_PASSWORD` sets the password. Without it, a random password is generated and printed once.
- Running it again does nothing if the user already exists.

Don't run it against production.
