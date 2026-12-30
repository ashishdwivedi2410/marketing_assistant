# Uploader agent

Team 06 Approval · step 4 of 5 · model: none · critical

Posts the approved video to each platform when its time comes, through the backend's integrations.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `schedule` | Posting time per platform, and why that time | Schedule |
| `platforms` | Where to post: youtube, instagram, tiktok, facebook... | job input |
| `final_video` | Finished video with music and levelled loudness | Sound |
| `post_ids` | Post id, URL and time per platform | Uploader |
| `publish_errors` | Platforms that failed to post, and why | Uploader |

Optional reads (used when present): `post_ids`, `publish_errors`.

## Writes

| Key | What it is |
| --- | --- |
| `post_ids` | Post id, URL and time per platform |
| `publish_errors` | Platforms that failed to post, and why |

## Connections

- Integrations (backend): `social.*`
- Tools: `publish`
- Runs after: nothing in its team (starts first)
- Runs in: publish

## Notes

- Platforms not due yet are scheduled: the backend runs the pipeline again at that time.
- Never posts to the same platform twice. Needs S3 so platforms can fetch the video.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
