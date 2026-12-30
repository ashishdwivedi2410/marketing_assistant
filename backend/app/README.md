# app

The backend's Python package. `main.py` builds the FastAPI app:

1. reads settings (`core/config.py`)
2. builds the shared services once (`services/container.py`): data store, model registry, router, integrations
3. adds CORS, error handlers, and the routes under `/api`
4. adds `GET /health`

| Folder | Role |
| --- | --- |
| `api/` | HTTP layer only: checks input, calls a service, returns JSON |
| `core/` | Settings, security, logging |
| `llm/` | AI model providers and the router |
| `integrations/` | Outside platforms and tools |
| `services/` | Business rules and data access |
| `workers/` | Background jobs |

Rule of thumb: routes stay thin, services hold the logic, integrations and providers only talk to outside APIs.
