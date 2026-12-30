# Schedule agent

Team 06 Approval · step 3 of 5 · model: none · critical

Picks when to post on each platform, in the workspace's time zone.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `platforms` | Where to post: youtube, instagram, tiktok, facebook... | job input |
| `timezone` | IANA time zone for posting times, e.g. Asia/Kolkata | job input |
| `brand_profile` | Brand name, tone, do/don't list, voice_id, music_url, post_immediately, avatar_id (HeyGen presenter), presenter_video_url (your own talking footage) | job input |
| `performance_history` | Metrics of past posts (loaded from the backend on every run) | backend (past post metrics) |

## Writes

| Key | What it is |
| --- | --- |
| `schedule` | Posting time per platform, and why that time |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: nothing in its team (starts first)
- Runs in: create, fix

## Notes

- Uses the brand's best hour from past posts once there are 3+ on a platform; until then, starting defaults you should tune.
- Set `brand_profile.post_immediately` to post right after approval.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
