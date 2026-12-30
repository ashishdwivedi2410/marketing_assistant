# Tracker agent

Team 02 Competitor · step 1 of 5 · model: none · non-critical

Pulls competitors' latest posts (last 30 days) with their numbers.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `competitor_accounts` | Competitor accounts per platform, e.g. {'youtube': ['UC...'], 'x': ['handle']} | job input |

## Writes

| Key | What it is |
| --- | --- |
| `competitor_posts` | Competitors' latest posts with views, likes, comments and publish time |

## Connections

- Integrations (backend): `social.youtube`
- Tools: none
- Runs after: nothing in its team (starts first)
- Runs in: create

## Notes

- Works for YouTube through the official API. Other platforms' official APIs don't share other accounts' posts, so they're listed as unsupported rather than scraped.
- Set competitors in the job input `competitor_accounts`, e.g. `{"youtube": ["UC..."]}`.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
