# database

Postgres tables for marketing-driver: users, connected accounts, pipeline jobs, agent runs, model usage, research, post metrics, and per-agent model settings. The backend reads and writes them through `SqlStore` (`backend/app/services/sql_store.py`) when `STORE_BACKEND=postgres`.

## Set up (local)

```bash
cd database
docker compose up -d                       # Postgres 16 + Redis
pip install -r requirements.txt
export DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/marketing_driver
alembic upgrade head                       # create the tables
cd .. && python -m database.seeds.seed     # demo login (prints the password)
```

Then in `backend/.env`: `STORE_BACKEND=postgres` and the same `DATABASE_URL`.

## Folders

| Folder | What's in it |
| --- | --- |
| `models/` | The tables as SQLAlchemy models. **The source of truth**: change tables here. |
| `schema/` | The same tables as readable SQL, generated from the models (don't edit) |
| `migrations/` | Alembic migrations that create and change the tables in a real database |
| `seeds/` | A demo user and workspace |

## Tables

| Table | Holds | Schema file |
| --- | --- | --- |
| `workspaces` | Each brand or client | 01_users_workspaces |
| `users` | Logins (bcrypt password hashes) | 01_users_workspaces |
| `connected_accounts` | Platform logins and keys, **encrypted** by the backend | 02_social_accounts |
| `oauth_states` | Short-lived links between a platform login and a workspace | 02_social_accounts |
| `webhook_events` | Notifications from platforms | 02_social_accounts |
| `jobs` | Each post in the pipeline: status, history, and the agents' shared state (JSONB) | 03_content_pipeline |
| `agent_runs` | Every agent run: ok or failed, seconds, notes | 04_agent_runs |
| `llm_usage` | Every AI model call: agent, provider, model, tokens, cost | 05_llm_usage |
| `research_snapshots` | Trends, keywords and competitor findings over time | 06_research |
| `post_metrics` | Views, likes, comments per post at 1h, 24h, 7d | 07_analytics |
| `agent_settings` | A workspace's model choice per agent (Settings page) | 08_agent_settings |

Everything belongs to a workspace and is deleted with it (`ON DELETE CASCADE`). Media files (videos, images, audio) live in S3; tables only store their keys.

## Change a table

1. Edit the model in `models/`.
2. `alembic revision --autogenerate -m "what changed"` (from `database/`, with `DATABASE_URL` set), then read the new file in `migrations/versions/`.
3. `alembic upgrade head`.
4. `python -m database.models.schema_sql` (from the repo root) to refresh `schema/`.
5. Backend tests check that the SQL files and the migrations still match the models.

The `docker-compose.yml` passwords are for your own machine. The live server (`../devops/docker-compose.prod.yml`) uses `POSTGRES_PASSWORD` from GitHub Secrets and backs the database up to S3 every night.
