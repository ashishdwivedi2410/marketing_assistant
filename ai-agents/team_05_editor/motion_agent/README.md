# Motion agent

Team 05 Editor · step 3 of 5 · model: none · non-critical

Adds a slow push-in zoom and each scene's on-screen text at the top.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `captioned_cut` | Rough cut with big burned-in captions | Captions |
| `scene_plan` | Timed scenes: id, voiceover words, shot (avatar/broll/text), footage query, on-screen text | Scenes |

## Writes

| Key | What it is |
| --- | --- |
| `motion_cut` | Captioned cut with slow zoom and on-screen text |

## Connections

- Integrations (backend): none
- Tools: `ffmpeg`, `storage`
- Runs after: Captions
- Runs in: create

## Notes

- Non-critical: if it fails, the Sound agent uses the captioned cut.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
