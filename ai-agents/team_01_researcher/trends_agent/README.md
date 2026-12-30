# Trends agent

Team 01 Researcher · step 1 of 5 · model: text: `grok`, falling back to `perplexity` · non-critical

Finds topics rising right now (the last 7 days) in the workspace's niche, using live search of X posts and the web, so every answer comes with sources.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `niche` | The workspace's subject and audience | job input |
| `region` | Two-letter country code to focus research on, e.g. IN | job input |
| `topic` | The topic the user picked, if any (else the Researcher picks one) | job input |

## Writes

| Key | What it is |
| --- | --- |
| `trend_candidates` | Rising topics with a trend score (1-10), why they're rising, and source URLs |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: nothing in its team (starts first)
- Runs in: create

## Notes

- Defaults to Grok, which searches X and the web while it answers. Perplexity (web search) is the backup.
- Google Trends has no generally available public API, so this agent doesn't use it.
- Reuses its answer for the same inputs for 6 hours (the backend's Redis cache), so repeat research costs nothing. Set by `cache_hours` in `connect.py`.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
