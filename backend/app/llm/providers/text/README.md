# text providers

| File | Name | SDK and API | Notes |
| --- | --- | --- | --- |
| `gpt.py` | `gpt` | `openai`, Responses API | If a model rejects `temperature` (reasoning models), it retries once without it |
| `claude.py` | `claude` | `anthropic`, Messages API | The current API has no temperature setting, so it's ignored. System messages are merged into `system` |
| `gemini.py` | `gemini` | `google-genai` | Assistant turns are sent with the role `model` |
| `perplexity.py` | `perplexity` | `openai` SDK pointed at Perplexity's Agent API | Uses `PERPLEXITY_PRESET` unless a model is set. Returns `citations` (source URLs) |
| `grok.py` | `grok` | `openai` SDK pointed at xAI's Responses API (`XAI_BASE_URL`) | Can search X posts and the web while it answers. Returns `citations` |

Perplexity is the default for the Keywords and Fact Check agents, because its answers come from live web search and include the sources.

Grok is the default for the Trends agent (live X and web search) and the 24h Watch agent (X search limited to competitors' accounts). Searching is set per call with `TextRequest.search`:

| `search` | What Grok may use |
| --- | --- |
| `None` (default) | The `GROK_SEARCH` setting, `x,web` unless you change it |
| `{}` | No search |
| `{"x": {...}, "web": {...}}` | Only these, with options. X: `allowed_x_handles` or `excluded_x_handles` (up to 20), `from_date` / `to_date` (`YYYY-MM-DD`). Web: `allowed_domains` or `excluded_domains` (up to 5) |

Grok decides when to search. X search is billed per post it fetches, on top of tokens. Other providers ignore `search`.
