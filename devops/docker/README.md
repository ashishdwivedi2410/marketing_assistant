# docker

| File | What it builds |
| --- | --- |
| `backend.Dockerfile` | One image for the API, the worker, the 30 agents and the database migrations. Python 3.13 with ffmpeg and a caption font. Build context `backend/`, plus the extra contexts `ai-agents` and `database` |
| `frontend.Dockerfile` | Builds the dashboard with Node, then serves it with nginx. `VITE_API_URL` (a build argument) is where the browser finds the API |
| `*.Dockerfile.dockerignore` | What never goes into each build (for example `backend/.env` and `node_modules`). Docker reads these because they're named after their Dockerfile |

You don't run these by hand: `../docker-compose.yml` (local) and the GitHub Actions workflow (production) pass the right contexts. To build one yourself from the repo root:

```bash
docker build -f devops/docker/backend.Dockerfile \
  --build-context ai-agents=ai-agents --build-context database=database backend
docker build -f devops/docker/frontend.Dockerfile --build-arg VITE_API_URL=http://localhost:8000 frontend
```
