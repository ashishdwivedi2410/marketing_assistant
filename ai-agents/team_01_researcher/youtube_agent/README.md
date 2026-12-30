# YouTube agent

Team 01 Researcher · step 3 of 5 · model: text: `gemini`, falling back to `gpt` · non-critical

Looks at the most-viewed YouTube videos in the niche from the last 14 days and explains what they have in common.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `niche` | The workspace's subject and audience | job input |
| `region` | Two-letter country code to focus research on, e.g. IN | job input |

## Writes

| Key | What it is |
| --- | --- |
| `youtube_insights` | Patterns, title formulas, typical length and gaps from top recent videos, plus the real stats |

## Connections

- Integrations (backend): `social.youtube`
- Tools: none
- Runs after: nothing in its team (starts first)
- Runs in: create

## Notes

- Needs `GOOGLE_API_KEY` in the backend, or a connected YouTube account. Skips itself otherwise.
- Keeps the real video stats in `top_videos`; the model only writes the patterns.
- Reuses its answer for the same inputs for 6 hours (the backend's Redis cache), so repeat research costs nothing. Set by `cache_hours` in `connect.py`.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
