# Cuts agent

Team 05 Editor · step 1 of 5 · model: none · critical

Builds the rough cut: one 1080x1920 segment per scene, timed to the voiceover, joined over the voice track.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `scene_plan` | Timed scenes: id, voiceover words, shot (avatar/broll/text), footage query, on-screen text | Scenes |
| `broll_clips` | One footage file per B-roll scene, with its source (stock or generated) | B-Roll |
| `synced_clip` | Presenter video with lips matched to the voiceover, or None | Lip Sync |
| `voice_track` | Voiceover audio file (MP3 or WAV), its length in seconds, which provider made it, and a fingerprint (sha1) | Voice |

## Writes

| Key | What it is |
| --- | --- |
| `rough_cut` | All scenes cut together over the voiceover (1080x1920) |

## Connections

- Integrations (backend): none
- Tools: `ffmpeg`, `storage`
- Runs after: nothing in its team (starts first)
- Runs in: create

## Notes

- Avatar scenes are cut from the avatar clip, B-roll scenes loop their clip, text scenes get a brand-colour card (`brand_profile.color`).
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
