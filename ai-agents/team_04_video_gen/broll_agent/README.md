# B-Roll agent

Team 04 Video Gen · step 4 of 5 · model: video: `kling`, falling back to `runway` · critical

Finds footage for every B-roll scene: free stock footage first (Pexels), and if nothing fits, generates a clip with Kling (falling back to Runway).

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `scene_plan` | Timed scenes: id, voiceover words, shot (avatar/broll/text), footage query, on-screen text | Scenes |
| `avatar_clip` | Presenter video file and where it came from (HeyGen, your footage, or reused), or None | AI Avatar |
| `fix_plan` | Agents to re-run and what each should change | Fixes |

Optional reads (used when present): `fix_plan`.

## Writes

| Key | What it is |
| --- | --- |
| `broll_clips` | One footage file per B-roll scene, with its source (stock or generated) |

## Connections

- Integrations (backend): `media.stock_footage`
- Tools: `storage`
- Runs after: Scenes, AI Avatar
- Runs in: create

## Notes

- Generated clips are 4, 6 or 8 seconds, which every video model accepts.
- Up to 3 generations run at once. `prompt.md` holds the video prompt.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
