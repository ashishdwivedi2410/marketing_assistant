# ai-agents

The 30 agents and the master orchestrator that turn one idea into a published short video. The backend runs them; they reach AI models and platforms only through the backend, so no API keys live here.

## How a post moves

| Team | Agents | Ends with |
| --- | --- | --- |
| 01 Researcher | Trends, Reddit, YouTube, Keywords, Ranker | the topic to make |
| 02 Competitor | Tracker, 24h Watch, Views, Viral Pick, Format | what's working, and the format to use |
| 03 Script & Hook | Style, Writer, Hooks, Scorer, Fact Check | a checked script with the best hook |
| 04 Video Gen | AI Avatar, Voice, Scenes, B-Roll, Lip Sync | voiceover, shot list, footage |
| 05 Editor | Cuts, Captions, Motion, Sound, Cover | the finished 1080x1920 video and cover |
| 06 Approval | Desk, Fixes, Schedule, Uploader, Analytics | human approval, posting, tracking |

The orchestrator runs one of three phases each time the backend calls it:

| Phase | When | What runs | Job ends as |
| --- | --- | --- | --- |
| create | a new job | teams 01-05, then Schedule and Desk | `awaiting_approval` |
| fix | the reviewer asks for changes | Fixes, the agents it names and everything that depends on them, then Schedule and Desk | `awaiting_approval` |
| publish | the reviewer approves | Uploader, then Analytics | `published` or `scheduled` |

Nothing is posted until a person approves it on the Approval Desk.

## Agents and their models

| Agent | Team | Model (fallback) |
| --- | --- | --- |
| Trends | 01 | grok, with live X and web search (perplexity) |
| Reddit | 01 | gemini (gpt) |
| YouTube | 01 | gemini (gpt) |
| Keywords | 01 | perplexity (gemini) |
| Ranker | 01 | claude (gpt) |
| Tracker, Views | 02 | none |
| 24h Watch | 02 | grok, with X search limited to competitors' accounts (no fallback) |
| Viral Pick | 02 | claude (gpt) |
| Format | 02 | gemini (gpt) |
| Style, Writer | 03 | claude (gpt) |
| Hooks | 03 | gpt (claude) |
| Scorer | 03 | claude (gemini) |
| Fact Check | 03 | perplexity (gpt) |
| AI Avatar | 04 | HeyGen (backend `media.avatar`) |
| Voice | 04 | ElevenLabs, OpenAI backup (backend `media.voice`) |
| Lip Sync | 04 | Sync, sync-3 (backend `media.lipsync`) |
| Scenes | 04 | claude (gpt) |
| B-Roll | 04 | kling (runway), after stock footage |
| Cuts, Captions, Motion, Sound | 05 | none (ffmpeg) |
| Cover | 05 | gpt-image (gemini-image) |
| Desk, Schedule, Uploader | 06 | none |
| Fixes | 06 | claude (gpt) |
| Analytics | 06 | gemini (gpt) |

Users can change any agent's model on the Settings page; the choice is saved in the backend and overrides `connect.py`.

## Folders

| Folder | What's in it |
| --- | --- |
| `orchestrator/` | `master_orchestrator.py` (picks the phase), `graph.py` (runs agents in order), `state.py` (the shared state) |
| `core/` | `base_agent.py`, `registry.py` (finds the 30 agents), `llm_client.py` (models via the backend), `tools.py` (media, ffmpeg, publishing) |
| `team_01_researcher/` … `team_06_approval/` | one folder per agent: `connect.py`, `agent.py`, `prompt.md` (model agents), `README.md`; plus `team.py` |
| `tests/` | connect-file checks, unit tests, and a full end-to-end run with real ffmpeg |

## Run it

The backend runs the pipeline. Point it here with `AI_AGENTS_PATH=../ai-agents` in `backend/.env` (the default), then create a job:

```bash
cd backend && uvicorn app.main:app --reload
# POST /api/pipeline/jobs  {"platforms": ["youtube"], "inputs": {"niche": "home fitness", "region": "IN", "timezone": "Asia/Kolkata"}}
```

Needs `ffmpeg` on the machine (or `pip install imageio-ffmpeg`), and S3 set up in the backend so platforms can fetch the finished video. Without S3, files are saved to a local folder (`AI_AGENTS_MEDIA_DIR`), which is fine for testing but can't be posted.

## Tests

```bash
cd ai-agents
pip install -r requirements.txt   # plus the backend's requirements-dev.txt
pytest                            # 36 tests, no API keys needed
```

## Add or change an agent

1. Edit its `connect.py` (what it reads and writes, its model, what it depends on).
2. Edit `agent.py` (`run()` returns the keys it writes) and `prompt.md`.
3. Run `pytest`: `test_connect_files.py` checks that every key it reads is written earlier, and that the backend's agent list still matches.
