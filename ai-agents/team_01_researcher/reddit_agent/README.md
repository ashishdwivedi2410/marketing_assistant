# Reddit agent

Team 01 Researcher · step 2 of 5 · model: text: `gemini`, falling back to `gpt` · non-critical

Reads top and hot Reddit posts about the niche and pulls out what people keep asking, struggling with, and arguing about.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `niche` | The workspace's subject and audience | job input |
| `subreddits` | Subreddits to research (default: all of Reddit) | job input |

## Writes

| Key | What it is |
| --- | --- |
| `reddit_insights` | Questions, pain points, debates and video ideas from Reddit, plus the top threads |

## Connections

- Integrations (backend): `sources.reddit`
- Tools: none
- Runs after: nothing in its team (starts first)
- Runs in: create

## Notes

- Searches the subreddits in the job's `subreddits` input, or all of Reddit if none are given.
- Skips itself (without failing) when Reddit keys aren't set.
- Reuses its answer for the same inputs for 6 hours (the backend's Redis cache), so repeat research costs nothing. Set by `cache_hours` in `connect.py`.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
