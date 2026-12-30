# routes

Everything is under `/api`. All routes need a login token except where marked.

| File | Routes | Used by |
| --- | --- | --- |
| `auth.py` | `POST /auth/register`, `POST /auth/login` (no login), `GET /auth/me` | Login page |
| `settings.py` | `GET /settings/llm/providers`, `POST /settings/llm/test`, `GET /settings/agents/llm`, `PUT` / `DELETE /settings/agents/{agent}/llm` | Settings page |
| `agents.py` | `GET /agents`, `GET /agents/{agent}` | Agents page |
| `llm.py` | `POST /llm/text`, `POST /llm/image`, `POST /llm/video`, `GET /llm/video/{provider}/{job_id}` | ai-agents (`X-Internal-Key`) |
| `pipeline.py` | `POST /pipeline/jobs`, `GET /pipeline/jobs`, `GET /pipeline/jobs/{id}`, `GET /pipeline/jobs/{id}/agent-runs` | Pipeline page |
| `approval.py` | `GET /approval/queue`, `POST /approval/{id}/approve`, `/reject`, `/changes` | Approval Desk page |
| `integrations.py` | `GET /integrations`, `GET /integrations/{name}/connect`, `GET /integrations/{name}/callback` (no login), `PUT /integrations/{name}/credentials`, `DELETE /integrations/{name}` | Integrations page |
| `media.py` | `GET /pipeline/jobs/{id}/media/{key}` (a short-lived link to preview a video, cover or voiceover), `GET /media/local/{token}` (no login; the signed link is the permission) | Approval Desk, Pipeline |
| `analytics.py` | `GET /analytics/usage`, `GET /analytics/posts`, `GET /analytics/research` | Analytics page |
| `webhooks.py` | `GET /webhooks/meta`, `POST /webhooks/{provider}` (no login; Meta's are signature-checked) | Platforms |

Integration names in URLs can be short (`youtube`) or full (`social.youtube`).

The OAuth callback URL to register with each platform is:
`{PUBLIC_BASE_URL}/api/integrations/{name}/callback`, for example `http://localhost:8000/api/integrations/youtube/callback`.
