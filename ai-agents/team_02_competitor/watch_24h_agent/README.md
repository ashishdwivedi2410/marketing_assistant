# 24h Watch agent

Team 02 Competitor · step 2 of 5 · model: text: `grok` (no fallback) · non-critical

Checks what competitors posted in the last 24 hours: how fast their YouTube posts are gaining views, and what they posted on X.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `competitor_posts` | Competitors' latest posts with views, likes, comments and publish time | Tracker |
| `competitor_accounts` | Competitor accounts per platform, e.g. {'youtube': ['UC...'], 'x': ['handle']} | job input |

Optional reads (used when present): `competitor_accounts`.

## Writes

| Key | What it is |
| --- | --- |
| `competitor_velocity` | Views per hour for competitor YouTube posts from the last 24 hours |
| `competitor_x_posts` | Competitors' X posts from the last 24 hours (text, link, views, likes), with a short summary |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: Tracker
- Runs in: create

## Notes

- YouTube: views per hour = current views / hours since publishing, from the Tracker's posts. No model needed.
- X: Grok reads the posts of the handles in `competitor_accounts.x` with live X search limited to those accounts. Skipped when there are no X handles.
- If the X part fails (no `XAI_API_KEY`, for example), the YouTube numbers are still kept and the error is in `competitor_x_posts.error`.
- X search is billed per post fetched, so keep the list to the accounts that matter (up to 20).
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
