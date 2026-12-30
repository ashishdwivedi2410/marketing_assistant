# Views agent

Team 02 Competitor · step 3 of 5 · model: none · non-critical

Finds competitor posts doing far better than that account usually does: at least 2x its median views, plus the 3 fastest starters.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `competitor_posts` | Competitors' latest posts with views, likes, comments and publish time | Tracker |
| `competitor_velocity` | Views per hour for competitor YouTube posts from the last 24 hours | 24h Watch |

## Writes

| Key | What it is |
| --- | --- |
| `competitor_outliers` | Competitor posts with 2x+ their usual views, or the fastest starters |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: 24h Watch
- Runs in: create

## Notes

- No model: plain numbers, so it's cheap and predictable.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
