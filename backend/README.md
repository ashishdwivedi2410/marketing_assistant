# backend

The FastAPI server for marketing-driver. It holds **every AI model connection** (GPT, Claude, Gemini, Perplexity, Grok, GPT Image, Gemini Image, Runway, Veo, Kling) and **every outside integration** (YouTube, Instagram, TikTok, Facebook, Reddit, Shopify, storage...). The frontend and the 30 agents both talk to the world only through this backend, so all API keys live in one place.

## Run it

```bash
cd backend
pip install -r requirements-dev.txt
cp .env.example .env          # add the API keys you have
uvicorn app.main:app --reload # http://localhost:8000/docs
pytest                        # no API keys needed; the Postgres tests run when TEST_DATABASE_URL is set
```

## Folders

| Folder | What's in it |
| --- | --- |
| `app/api/` | HTTP routes the frontend and ai-agents call |
| `app/core/` | Settings, passwords and login tokens, logging |
| `app/llm/` | Every AI model: one interface, a router with fallback, cost logging |
| `app/integrations/` | YouTube, Instagram, TikTok, Facebook, Reddit, Shopify, WooCommerce, voice, stock footage, captions, S3 |
| `app/services/` | Business logic used by the routes, the data store, and the Redis cache |
| `app/workers/` | Background jobs: run the pipeline, wait for videos, publish, pull metrics |
| `tests/` | Tests with fake models and mocked platform APIs |

## AI models

| Provider name | Kind | Env keys | Default model (change in .env) |
| --- | --- | --- | --- |
| `gpt` | text | `OPENAI_API_KEY` | `OPENAI_MODEL` |
| `claude` | text | `ANTHROPIC_API_KEY` | `ANTHROPIC_MODEL` |
| `gemini` | text | `GEMINI_API_KEY` | `GEMINI_MODEL` |
| `perplexity` | text, with web sources | `PERPLEXITY_API_KEY` | `PERPLEXITY_PRESET` or `PERPLEXITY_MODEL` |
| `grok` | text, with live X and web search | `XAI_API_KEY` | `GROK_MODEL` |
| `gpt-image` | image | `OPENAI_API_KEY` | `OPENAI_IMAGE_MODEL` |
| `gemini-image` | image | `GEMINI_API_KEY` | `GEMINI_IMAGE_MODEL` |
| `runway` | video | `RUNWAYML_API_SECRET` | `RUNWAY_MODEL` |
| `veo` | video | `GEMINI_API_KEY` or `GOOGLE_CLOUD_PROJECT` | `VEO_MODEL` (required) |
| `kling` | video | `KLING_API_KEY` | `KLING_MODEL` |

Each agent has a main provider and a fallback (see `app/services/agent_catalog.py`). Users can change both per agent on the Settings page.

## How the agents use it

Agents call `POST /api/llm/text` (or `/image`, `/video`) with the header `X-Internal-Key: <INTERNAL_API_KEY>` and `X-Workspace-Id`. They send their agent name, and the backend picks the model, falls back if it fails, and logs the cost.

```json
POST /api/llm/text
{"agent": "writer_agent", "system": "You write short video scripts", "prompt": "Script about 5-minute home workouts"}
```

## What's built, what's next

- Built: all 10 model providers, router with fallback, cost log, login, per-agent model settings, pipeline jobs, approval desk, OAuth for YouTube / Instagram / TikTok / Facebook / Search Console, publishing to YouTube / Instagram / TikTok / Facebook, Reddit, Shopify, WooCommerce, ElevenLabs voice (OpenAI backup), HeyGen avatar, Sync lip sync, Pexels footage, OpenAI captions, S3 storage, webhooks.
- Planned (files exist, raise "not built yet"): posting to X, LinkedIn and Pinterest; Google Trends.
- Cache: research lookups (YouTube, Reddit, Pexels, the research agents' answers) are reused for `CACHE_TTL_HOURS` (default 6). Redis when `CACHE_URL` is set, in memory otherwise.
- Live server: Docker images built by GitHub Actions and deployed to AWS EC2. See `../devops/README.md`.
- Data: `STORE_BACKEND=memory` (default, wiped on restart) or `STORE_BACKEND=postgres` (the tables in `../database`; run its migrations first). Use Postgres whenever `QUEUE_ENABLED=true`, because the worker is a separate process.
