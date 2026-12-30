# api

The HTTP layer.

- `deps.py`: shared dependencies.
  - `get_services`: the shared services object.
  - `current_user`: reads the `Authorization: Bearer <token>` login token.
  - `user_or_agent`: also accepts `X-Internal-Key` from the ai-agents, with `X-Workspace-Id` saying which workspace the call is for.
- `routes/`: one file per area of the app (see its README).

Errors raised by services are turned into HTTP codes in one place, `app/main.py` (`ERROR_STATUS`). That's why most routes have no try/except. Open `/docs` on a running server to try every route.
