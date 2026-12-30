# Desk agent

Team 06 Approval · step 1 of 5 · model: none · critical

Puts the finished post on the Approval Desk and stops the pipeline until a person approves, rejects, or asks for changes.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `final_video` | Finished video with music and levelled loudness | Sound |
| `cover_options` | Cover / thumbnail image files with their title text | Cover |
| `post_title` | Post title (under 100 characters) | Writer |
| `post_caption` | Post caption | Writer |
| `hashtags` | Up to 15 hashtags | Writer |
| `fact_check_report` | Each claim with its verdict and source | Fact Check |
| `schedule` | Posting time per platform, and why that time | Schedule |
| `platforms` | Where to post: youtube, instagram, tiktok, facebook... | job input |

## Writes

| Key | What it is |
| --- | --- |
| `approval_status` | pending, approved, rejected, or changes_requested |
| `review_package` | Everything the reviewer sees on the Approval Desk |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: Schedule
- Runs in: create, fix

## Notes

- Nothing is ever posted without a person's approval.
- The reviewer sees the video, cover, title, caption, hashtags, posting times, and any flagged claims.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
