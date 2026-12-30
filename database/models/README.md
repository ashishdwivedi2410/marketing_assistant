# models

The tables as SQLAlchemy 2.0 models. This is the one place tables are defined; the schema SQL files and migrations come from here.

| File | Tables |
| --- | --- |
| `base.py` | `Base`, constraint naming, and shared column types: `Json` (JSONB on Postgres), `BigId`, `Timestamp` (with time zone) |
| `users.py` | `Workspace`, `User` |
| `accounts.py` | `ConnectedAccount`, `OAuthState`, `WebhookEvent` |
| `pipeline.py` | `Job` |
| `agents.py` | `AgentRun`, `AgentSetting` |
| `usage.py` | `LlmUsage` |
| `research.py` | `ResearchSnapshot` |
| `analytics.py` | `PostMetric` |
| `schema_sql.py` | Writes `../schema/*.sql` from these models: `python -m database.models.schema_sql` |

Each table's `info["schema_file"]` says which SQL file it goes in, and its `comment` describes it (the comment is also stored in Postgres).

Use them with `from database.models import Job, User, ...` (the repo root must be on the Python path; the backend adds it for you).
