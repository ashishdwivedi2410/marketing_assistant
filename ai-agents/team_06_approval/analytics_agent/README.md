# Analytics agent

Team 06 Approval · step 5 of 5 · model: text: `gemini`, falling back to `gpt` · non-critical

After posting, schedules metric pulls at 1 hour, 24 hours and 7 days, and turns past results into lessons for the next posts.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `post_ids` | Post id, URL and time per platform | Uploader |
| `performance_history` | Metrics of past posts (loaded from the backend on every run) | backend (past post metrics) |

## Writes

| Key | What it is |
| --- | --- |
| `performance` | Metric pulls scheduled, and lessons from past results |

## Connections

- Integrations (backend): `social.*`
- Tools: none
- Runs after: Uploader
- Runs in: publish

## Notes

- Lessons need at least 3 posts with metrics; before that there's no model call.
- The Ranker, Scorer and Schedule agents read these results on the next run.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
