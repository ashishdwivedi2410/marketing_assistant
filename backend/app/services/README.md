# services

Business logic. Routes and workers call these; these call the store, the model router and the integrations.

| File | What it does |
| --- | --- |
| `container.py` | Builds the shared objects once: store, model registry, router, cost tracker, integrations, token cipher |
| `store.py` | `MemoryStore`: no setup, single process, lost on restart. `create_store()` picks the store from `STORE_BACKEND`. |
| `sql_store.py` | `SqlStore`: the same methods on Postgres, using the tables in `../database/models` |
| `cache.py` | The cache for repeated research lookups: Redis when `CACHE_URL` is set (production gives it its own Redis), in memory otherwise, off with `CACHE_TTL_HOURS=0`. Integrations use it through `Integration.cached()`, and research agents through `cache_hours` in their `connect.py`. If Redis is down, lookups just run normally |
| `agent_catalog.py` | The 30 agents, their teams, and their default model + fallback |
| `auth_service.py` | Register and log in |
| `settings_service.py` | Per-agent model choices, and the "test this provider" button |
| `pipeline_service.py` | Create jobs (with optional `inputs` for the agents: niche, region, timezone, brand_profile, competitor_accounts...), move them between statuses, keep a history |
| `approval_service.py` | Approve, reject or request changes. Approving or requesting changes hands the job back to the pipeline. Nothing posts without approval. |
| `integration_service.py` | OAuth start and finish, saving credentials, getting a valid (refreshed) token |
| `analytics_service.py` | Model usage and cost, post metrics |

## Job statuses

`queued` → `running` → `awaiting_approval` → `approved` → (`scheduled`) → `published`

Side paths: `waiting_for_agents` (the ai-agents folder isn't installed yet), `changes_requested`, `rejected`, `failed`.
