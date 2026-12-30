# core

What every agent is built on.

| File | What it does |
| --- | --- |
| `base_agent.py` | `BaseAgent` (every agent extends it) and `AgentContext` (the job, the state, the model client, the tools). `ask_json()` sends the agent's `prompt.md` to its model and parses the JSON reply, asking once more if the JSON is broken. |
| `registry.py` | Finds the 30 agents: each `team_*/<name>_agent/` folder with a `connect.py` and `agent.py`. |
| `llm_client.py` | Models through the backend. `InProcessLLM` calls the backend's model router directly (normal use, inside the backend worker). `HttpLLM` calls `POST /api/llm/*` with `X-Internal-Key` (to try agents against a running backend). |
| `tools.py` | Backend integrations, media files (S3, or a local folder), ffmpeg, publishing, JSON parsing, prompt templates, caption files. |

## connect.py fields

| Field | Meaning |
| --- | --- |
| `agent`, `name`, `team`, `order` | Who it is and where it sits (order 1-5 inside its team) |
| `llm` | `uses_llm`, `kind` (text / image / video), `provider`, `fallback`, `model` (None = provider default), `temperature`, `max_tokens`, optional `cache_hours` (reuse a good answer for the same prompt this long, through the backend's Redis cache; the research agents use it) |
| `integrations` | Backend integrations it calls, e.g. `social.youtube`, `media.voice` (`social.*` = every platform on the job) |
| `tools` | Local tools: `ffmpeg`, `storage`, `publish` |
| `reads` | State keys it needs |
| `optional_reads` | State keys it uses when present (e.g. `fix_plan` on a fix run) |
| `writes` | State keys it produces. `run()` may return only these, plus control keys starting with `_` |
| `depends_on` | Agents in the same team that must finish first. Agents with no dependency between them run at the same time. |
| `runs_in` | Phases it runs in: `create`, `fix`, `publish` |
| `critical` | True: if it fails, the run stops. False: its outputs become empty and the run goes on. |
| `loop_back_to` | An earlier agent to repeat from when this one returns `_loop_back` (the Scorer uses this) |
| `human_in_loop` | True for the Desk, where the pipeline waits for a person |

## Control keys an agent can return

`_loop_back` (repeat from `loop_back_to`), `_resume_at` (run the pipeline again at this unix time), `_enqueue` (backend jobs to schedule), `_new_posts` (platforms posted to), `_note` (one line in the agent log).

## Prompt files

`prompt.md` is split by `## ` headings. Text agents have `## System` and `## User`; the Cover and B-Roll agents have a single `## Image prompt` / `## Video prompt`. Placeholders look like `{{topic}}`; lists and dicts are inserted as JSON.
