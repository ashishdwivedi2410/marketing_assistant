# llm

Every AI model the system uses, behind one interface.

| File | What it does |
| --- | --- |
| `base.py` | Request and result types, plus three interfaces: `TextProvider`, `ImageProvider`, `VideoProvider` |
| `registry.py` | The list of providers by name (`gpt`, `claude`, `gemini`, `perplexity`, `gpt-image`, `gemini-image`, `runway`, `veo`) |
| `router.py` | Picks the provider for each agent and falls back if it fails |
| `cost_tracker.py` | Logs every call: agent, provider, model, tokens, and cost (if you give it a price table) |
| `providers/` | One file per provider (see its README) |

## How a call is routed

1. The agent sends its default choice, e.g. `claude` with fallback `gpt`.
2. If the user changed that agent on the Settings page, the saved choice wins.
3. The router calls the main provider. If it errors, times out (`LLM_TIMEOUT_SECONDS`), or has no API key, it tries the fallback.
4. Every attempt is logged, including failed ones.

A model name override only goes to the main provider. The fallback always uses its own default model.

## Add a new model provider

1. Create `providers/<text|image|video>/<name>.py` with a class that extends the right interface.
2. Add one line to `PROVIDERS` in `registry.py`.
3. Add its env keys to `core/config.py` and `.env.example`.
