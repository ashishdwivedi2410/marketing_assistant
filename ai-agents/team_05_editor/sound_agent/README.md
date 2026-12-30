# Sound agent

Team 05 Editor · step 4 of 5 · model: none · critical

Adds background music that ducks under the voice, then levels loudness for social platforms.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `motion_cut` | Captioned cut with slow zoom and on-screen text | Motion |
| `captioned_cut` | Rough cut with big burned-in captions | Captions |
| `music_url` | Background music file URL for the Sound agent | job input |
| `brand_profile` | Brand name, tone, do/don't list, voice_id, music_url, post_immediately, avatar_id (HeyGen presenter), presenter_video_url (your own talking footage) | job input |

## Writes

| Key | What it is |
| --- | --- |
| `final_video` | Finished video with music and levelled loudness |

## Connections

- Integrations (backend): none
- Tools: `ffmpeg`, `storage`
- Runs after: Motion
- Runs in: create

## Notes

- Music from the job's `music_url` or `brand_profile.music_url`. Without music, it only levels loudness.
- Use music you have the rights to.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
