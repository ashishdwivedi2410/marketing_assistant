# tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

No API keys or network are needed: model SDKs are replaced with fakes, and platform APIs are mocked with `respx`.

| File | What it checks |
| --- | --- |
| `conftest.py` | Test settings (no `.env`), a `FakeText` provider, a logged-in client, `wait_for()` for background jobs |
| `test_llm_router.py` | Main provider, fallback on error / timeout / missing key, saved overrides, cost estimates |
| `test_text_providers.py` | GPT, Claude, Gemini, Perplexity, GPT Image, Gemini Image send the right request and read the reply |
| `test_video_providers.py` | Runway and Veo start jobs and map statuses |
| `test_new_providers.py` | Grok (search options, sources), Kling (portrait text-to-video, image-to-video, statuses, errors), HeyGen (audio upload, render, status), Sync (lip sync, nothing to change, rejected), the voice falling back from ElevenLabs to OpenAI, and the cache (memory, Redis outages, a YouTube search reused) |
| `test_api.py` | Every route: login, settings, model calls with the internal key, jobs, approval, integrations, webhooks |
| `test_stores.py` | Memory and SQL stores behave the same (memory and SQLite always; Postgres when `TEST_DATABASE_URL` is set); schema SQL files and migrations match the models |
| `test_integrations.py` | YouTube search and upload, Instagram Reels, TikTok, Reddit, and a full TikTok login → approved post → published flow |
