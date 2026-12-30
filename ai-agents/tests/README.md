# tests

```bash
cd ai-agents
pytest
```

No API keys or network needed. The backend folder must sit next to this one (`../backend`), since the agents run inside it.

| File | What it checks |
| --- | --- |
| `conftest.py` | Puts ai-agents and backend on the path; `make_ctx` builds a context with fakes |
| `fakes.py` | `FakeLLM` (a preset reply per agent) and `FakeTools` (fake integrations, temp media folder) |
| `test_connect_files.py` | 30 agents, 5 per team; every folder has its files and a README; every key an agent reads is written earlier; each key has one writer; providers and integrations exist in the backend; the backend's agent list matches |
| `test_graph.py` | Run order (waves), phases of team 06, what a fix re-runs, the Scorer loop and its limit, critical vs non-critical failures |
| `test_agents.py` | Each agent's logic with fake models: ranking, competitor maths, Scorer loop flag, B-roll stock-then-generate, captions timing, schedule, uploader never posting twice, fixes filtering, and more |
| `test_new_agents.py` | The agents on the newer providers: Trends and 24h Watch on Grok (X search limited to competitors, YouTube numbers kept if X fails), B-Roll on Kling, the OpenAI backup voice saved as WAV with a fingerprint, HeyGen without S3 (voice uploaded directly), presenter footage and reused clips going through Sync, Lip Sync passing matching clips through, and a research answer reused from the cache |
| `test_pipeline.py` | End to end through the backend worker with **real ffmpeg**: create (builds a real 1080x1920 video) → request changes (only the Cover re-runs) → approve (posted, 3 metric pulls scheduled) → re-run (no double post); and a failed agent keeps earlier work. Skipped if ffmpeg isn't installed. |
