# pages

| File | Path | Backend routes it uses |
| --- | --- | --- |
| `Login.jsx` | shown when signed out | `POST /auth/login`, `POST /auth/register` |
| `Dashboard.jsx` | `/` | `GET /pipeline/jobs`, `GET /agents`, `GET /analytics/usage`, `GET /settings/llm/providers` |
| `Pipeline.jsx` | `/pipeline`, `/pipeline/:jobId` (`?new=1` opens the form) | `GET /pipeline/jobs`, `GET /pipeline/jobs/{id}`, `POST /pipeline/jobs`, `GET /agents`, media links |
| `ApprovalDesk.jsx` | `/approval` (`?job=` picks a post) | `GET /approval/queue`, `POST /approval/{id}/approve`, `/changes`, `/reject`, media links |
| `Calendar.jsx` | `/calendar` | `GET /pipeline/jobs` (reads each job's `schedule` and `post_ids`) |
| `Agents.jsx` | `/agents` | `GET /agents` |
| `Analytics.jsx` | `/analytics` | `GET /analytics/posts`, `GET /analytics/usage`, `GET /analytics/research` |
| `Integrations.jsx` | `/integrations` (`?connected=` / `?error=` after a platform login) | `GET /integrations`, `GET /integrations/{name}/connect`, `PUT .../credentials`, `DELETE /integrations/{name}` |
| `Settings.jsx` | `/settings` | `GET /settings/llm/providers`, `POST /settings/llm/test`, `GET /settings/agents/llm`, `PUT` / `DELETE /settings/agents/{agent}/llm` |

Every page handles three states: loading, an error (with the backend's message), and empty (with what to do next).
