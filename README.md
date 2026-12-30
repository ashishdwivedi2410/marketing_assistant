# marketing-driver

A social media management agent. You give it a topic. Then 30 AI agents in 6 teams research it, study competitors, write the script, make and edit a short vertical video, and wait for your approval. Once you approve, it posts the video to your accounts and tracks how it does.

## How a post moves

1. **Researcher**: finds rising topics (trends, Reddit, YouTube, keywords) and ranks them.
2. **Competitor**: checks what competitors posted and which formats are getting views.
3. **Script & Hook**: writes the script and opening lines, scores them (and rewrites if the score is low), and checks the facts.
4. **Video Gen**: makes the voiceover, plans the scenes, and finds or generates the clips.
5. **Editor**: cuts the video and adds captions, motion, sound and a cover.
6. **Approval**: puts the post on the Approval desk and waits for you. You approve it, ask for changes (only the agents affected run again), or reject it. Approved posts are scheduled, posted, and their stats are collected.

## The folders

```
Browser ──► frontend (dashboard, :5173)
                 │
                 ▼
            backend API (:8000) ─────────► Postgres   (tables from database/)
                 │ queues jobs
                 ▼
               Redis ──► worker: backend + ai-agents (the 30 agents)        Redis cache: research lookups
                                  ├─► AI models: GPT, Claude, Gemini, Perplexity, Grok, Runway, Veo, Kling
                                  ├─► Media: ElevenLabs / OpenAI voice, HeyGen, Sync, Pexels
                                  ├─► Platforms: YouTube, Instagram, Facebook, TikTok, Shopify ...
                                  └─► S3: videos, voiceovers, covers
```

| Folder | What's in it |
| --- | --- |
| [`frontend/`](frontend/README.md) | The dashboard: Pipeline, Approval desk, Calendar, Agents, Analytics, Integrations, Settings |
| [`backend/`](backend/README.md) | The API, every AI model connection (with a backup model for each agent), every platform integration, and the background jobs |
| [`ai-agents/`](ai-agents/README.md) | The master orchestrator and the 30 agents. Each agent has its own `connect.py` (which model, tools and data it uses), `agent.py`, and README |
| [`database/`](database/README.md) | The tables, migrations, a demo login, and local Postgres + Redis |
| [`devops/`](devops/README.md) | Docker (local and production), the deploy to AWS EC2 at https://livetestingserver.com, S3, Redis, HTTPS, backups. The GitHub Actions workflow is in `.github/workflows/deploy.yml` |

API keys live in `backend/.env` on your machine, and in GitHub Secrets for the live server. The browser never sees them, and the agents reach AI models through the backend.

## Start everything

You need [Docker](https://docs.docker.com/get-docker/) with Compose 2.24 or newer.

```bash
cp backend/.env.example backend/.env    # add your keys here (you can start without any)
docker compose -f devops/docker-compose.yml up --build
```

Tip: run `export COMPOSE_FILE=devops/docker-compose.yml` once per terminal, and you can leave out `-f devops/docker-compose.yml` in every command below.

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
| `ELEVENLABS_API_KEY`, or just your `OPENAI_API_KEY` | The voiceover. OpenAI is the backup voice when ElevenLabs isn't set up |
| `PEXELS_API_KEY` (free) or `KLING_API_KEY` | Video clips: stock footage first, Kling clips when nothing fits (Runway is Kling's backup) |

To post, you also need:

- An S3 bucket (`S3_*`, `AWS_*`), because platforms fetch the finished video from a public link.
- The platform's app keys (for example `GOOGLE_CLIENT_ID` for YouTube). Then log in to that account on the Integrations page.

Worth adding:

| Key | Used for |
| --- | --- |
| `XAI_API_KEY` (Grok) | Trends from X and the web, and competitors' X posts from the last 24 hours (put their handles in "Competitor X accounts" when you start a post) |
| `HEYGEN_API_KEY` and `HEYGEN_AVATAR_ID` | An AI presenter speaking the voiceover. Without it, every scene uses clips |
| `SYNC_API_KEY` | Lip sync for your own presenter footage (`presenter_video_url` in the brand profile), and cheaper fixes that reuse the last HeyGen clip. Needs S3 |
| `PERPLEXITY_API_KEY` | Fact checks, keywords, and the backup for Trends |
| `GEMINI_API_KEY` | Reddit, YouTube and format research, analytics |

Optional: Reddit keys and `GOOGLE_API_KEY` (research; these agents are skipped if they're missing), and `OPENAI_TRANSCRIBE_MODEL` (exact caption timing instead of estimated).

After you change `backend/.env`, run `docker compose -f devops/docker-compose.yml up -d` again so the API and worker pick it up.

## Everyday commands

```bash
docker compose -f devops/docker-compose.yml up -d                 # start in the background
docker compose -f devops/docker-compose.yml logs -f worker        # watch the agents work
docker compose -f devops/docker-compose.yml up -d --build         # after changing code
docker compose -f devops/docker-compose.yml down                  # stop (your data stays)
docker compose -f devops/docker-compose.yml down -v               # stop and delete all data: database, queue and saved videos

# Optional demo login (prints the password)
docker compose -f devops/docker-compose.yml run --rm -w /app migrate python -m database.seeds.seed
```

## Working on the code

For hot reload, run only Postgres and Redis in Docker and the rest on your machine. You need Python 3.13, Node 22 or newer, and ffmpeg.

```bash
docker compose -f devops/docker-compose.yml up -d postgres redis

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

If the full Docker setup is also running, stop its copies first so the ports are free: `docker compose -f devops/docker-compose.yml stop api worker frontend`.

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

## Going live

The live server is AWS EC2 at **https://livetestingserver.com**. Every push to `main` runs the tests, builds the Docker images and deploys them through GitHub Actions. Your keys are kept in GitHub Secrets, files in S3, and Redis runs the job queue and a cache. The one-time AWS, DNS and GitHub setup is step by step in [`devops/README.md`](devops/README.md). To test all your keys at once, run **Actions → Check API keys** in GitHub.

## If something's wrong

- **"port is already allocated"**: something else is using 5432, 6379, 8000 or 5173. Stop it, or change the left-hand number under `ports:` (for 5432 and 6379, that's in `database/docker-compose.yml`).
- **The dashboard can't reach the API**: run `docker compose -f devops/docker-compose.yml ps` and check that `api` is healthy. If you moved the API to another address, rebuild the frontend with `VITE_API_URL` and add the dashboard's address to `CORS_ORIGINS`.
- **An agent fails with "no API key set"**: add the key to `backend/.env`, then `docker compose -f devops/docker-compose.yml up -d`. On the live server, add it as a GitHub Secret and deploy again.
- **Posting fails with "no final video ... set up S3"**: posting needs S3. See "Keys you'll need".
- **Data you added before is missing**: running `docker compose` inside `database/` uses its own volume, separate from this one.