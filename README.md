# marketing-driver

A social media management agent. You give it a topic. Then 30 AI agents in 6 teams research it, study competitors, write the script, make and edit a short vertical video, and wait for your approval. Once you approve, it posts the video to your accounts and tracks how it does.

## How a post moves

1. **Researcher**: finds rising topics (trends, Reddit, YouTube, keywords) and ranks them.
2. **Competitor**: checks what competitors posted and which formats are getting views.
3. **Script & Hook**: writes the script and opening lines, scores them (and rewrites if the score is low), and checks the facts.
4. **Video Gen**: makes the voiceover, plans the scenes, and finds or generates the clips.
5. **Editor**: cuts the video and adds captions, motion, sound and a cover.
6. **Approval**: puts the post on the Approval desk and waits for you. You approve it, ask for changes (only the agents affected run again), or reject it. Approved posts are scheduled, posted, and their stats are collected.

## The four folders

```
Browser ──► frontend (dashboard, :5173)
                 │
                 ▼
            backend API (:8000) ─────────► Postgres   (tables from database/)
                 │ queues jobs
                 ▼
               Redis ──► worker: backend + ai-agents (the 30 agents)
                                  ├─► AI models: GPT, Claude, Gemini, Perplexity, Runway, Veo
                                  └─► Platforms: YouTube, Instagram, Facebook, TikTok, Shopify ...
```

| Folder | What's in it |
| --- | --- |
| [`frontend/`](frontend/README.md) | The dashboard: Pipeline, Approval desk, Calendar, Agents, Analytics, Integrations, Settings |
| [`backend/`](backend/README.md) | The API, every AI model connection (with a backup model for each agent), every platform integration, and the background jobs |
| [`ai-agents/`](ai-agents/README.md) | The master orchestrator and the 30 agents. Each agent has its own `connect.py` (which model, tools and data it uses), `agent.py`, and README |
| [`database/`](database/README.md) | The tables, migrations, a demo login, and local Postgres + Redis |

API keys only ever live in `backend/.env`. The browser never sees them, and the agents reach AI models through the backend.

## Start everything

You need [Docker](https://docs.docker.com/get-docker/) with Compose 2.24 or newer.

```bash
cp backend/.env.example backend/.env    # add your keys here (you can start without any)
docker compose up --build
```

The first build takes a few minutes. Then open **http://localhost:5173** and create an account.

| What starts | Address |
| --- | --- |
| Dashboard | http://localhost:5173 |
| API (and its docs) | http://localhost:8000/docs |
| Postgres | localhost:5432 (user and password `postgres`) |
| Redis | localhost:6379 |

The `migrate` service creates the tables and then stops. That's expected.

## Keys you'll need

Without keys you can sign in and start a post, but the agents stop at the first step that needs an AI model. The Settings page shows which models are connected, and each agent's note on the Pipeline page says what it's missing.

To get a finished video onto the Approval desk with the default settings, add these to `backend/.env`:

| Key | Used for |
| --- | --- |
| `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` | Writing, ranking, scoring and scene planning. Prefer one provider? Change each agent's main and backup model on the Settings page |
| `ELEVENLABS_API_KEY` | The voiceover |
| `PEXELS_API_KEY` (free) or `RUNWAYML_API_SECRET` | Video clips: stock footage first, generated clips when nothing fits |

To post, you also need:

- An S3 bucket (`S3_*`, `AWS_*`), because platforms fetch the finished video from a public link.
- The platform's app keys (for example `GOOGLE_CLIENT_ID` for YouTube). Then log in to that account on the Integrations page.

Optional: `PERPLEXITY_API_KEY` (fact checks and research), `GEMINI_API_KEY`, Reddit keys and `GOOGLE_API_KEY` (research; these agents are skipped if they're missing), and `OPENAI_TRANSCRIBE_MODEL` (exact caption timing instead of estimated).

After you change `backend/.env`, run `docker compose up -d` again so the API and worker pick it up.

## Everyday commands

```bash
docker compose up -d                 # start in the background
docker compose logs -f worker        # watch the agents work
docker compose up -d --build         # after changing code
docker compose down                  # stop (your data stays)
docker compose down -v               # stop and delete all data: database, queue and saved videos

# Optional demo login (prints the password)
docker compose run --rm -w /app migrate python -m database.seeds.seed
```

## Working on the code

For hot reload, run only Postgres and Redis in Docker and the rest on your machine. You need Python 3.13, Node 22 or newer, and ffmpeg.

```bash
docker compose up -d postgres redis

# Backend (in backend/): set STORE_BACKEND=postgres in .env
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
(cd ../database && alembic upgrade head)
uvicorn app.main:app --reload

# Agents: with QUEUE_ENABLED=false they run inside the API, so there's nothing else to start.
# With QUEUE_ENABLED=true, also run (in backend/):  arq app.workers.worker.WorkerSettings

# Frontend (in frontend/)
npm install && npm run dev
```

If the full Docker setup is also running, stop its copies first so the ports are free: `docker compose stop api worker frontend`.

Tests:

```bash
cd backend && pytest       # set TEST_DATABASE_URL to also run the Postgres tests
cd ai-agents && pytest     # includes a full run that renders a real video with ffmpeg
cd frontend && npm run build
```

## Not built yet

Each of these has a file in `backend/app/integrations/` with the next steps, and shows as "Coming later" in the app:

- Posting to X, LinkedIn and Pinterest
- Google Trends research
- AI avatar and lip sync. Until then, videos use voiceover over clips.

## Going to production

`docker-compose.yml` is set up for your own machine. On a server:

- Set `ENVIRONMENT=production`, a `JWT_SECRET` of 32+ characters, and a `TOKEN_ENCRYPTION_KEY`. The backend won't start without them.
- Use a real database password (or a managed Postgres and Redis), and don't publish ports 5432 and 6379.
- Put HTTPS in front (nginx, Caddy or a load balancer).
- Set `PUBLIC_BASE_URL`, `FRONTEND_URL` and `CORS_ORIGINS` to your domains, and rebuild the frontend with `VITE_API_URL=https://your-api-domain docker compose build frontend`.
- Point each platform app's login redirect at `PUBLIC_BASE_URL`.
- Set up S3, so videos are stored outside the server.

## If something's wrong

- **"port is already allocated"**: something else is using 5432, 6379, 8000 or 5173. Stop it, or change the left-hand number under `ports:` (for 5432 and 6379, that's in `database/docker-compose.yml`).
- **The dashboard can't reach the API**: run `docker compose ps` and check that `api` is healthy. If you moved the API to another address, rebuild the frontend with `VITE_API_URL` and add the dashboard's address to `CORS_ORIGINS`.
- **An agent fails with "no API key set"**: add the key to `backend/.env`, then `docker compose up -d`.
- **Posting fails with "no final video ... set up S3"**: posting needs S3. See "Keys you'll need".
- **Data you added before is missing**: running `docker compose` inside `database/` uses its own volume, separate from this one.
