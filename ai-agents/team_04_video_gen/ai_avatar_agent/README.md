# AI Avatar agent

Team 04 Video Gen · step 1 of 5 · model: none · non-critical

Makes a presenter clip that speaks the voiceover. Tries three ways, in this order.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `scene_plan` | Timed scenes: id, voiceover words, shot (avatar/broll/text), footage query, on-screen text | Scenes |
| `voice_track` | Voiceover audio file (MP3 or WAV), its length in seconds, which provider made it, and a fingerprint (sha1) | Voice |
| `brand_profile` | Brand name, tone, do/don't list, voice_id, music_url, post_immediately, avatar_id (HeyGen presenter), presenter_video_url (your own talking footage) | job input |
| `avatar_clip` | Presenter video file and where it came from (HeyGen, your footage, or reused), or None | AI Avatar |

Optional reads (used when present): `avatar_clip`.

## Writes

| Key | What it is |
| --- | --- |
| `avatar_clip` | Presenter video file and where it came from (HeyGen, your footage, or reused), or None |

## Connections

- Integrations (backend): `media.avatar`, `media.lipsync`
- Tools: `storage`
- Runs after: Scenes, Voice
- Runs in: create

## Notes

- 1. Your own footage: set `brand_profile.presenter_video_url` to a public clip of you talking to camera. The Lip Sync agent matches the lips with Sync.
- 2. Reuse: on a fix where only the voiceover changed, it keeps the last HeyGen clip and lets Lip Sync re-match the lips, which costs far less than a new render.
- 3. HeyGen: renders the presenter from `brand_profile.avatar_id` (or `HEYGEN_AVATAR_ID`) speaking the voiceover. HeyGen drives the lips from the audio itself.
- 1 and 2 need `SYNC_API_KEY` and S3. HeyGen works without S3: the voice file is uploaded to HeyGen directly.
- With none of these set up it returns no clip, and every scene uses B-roll.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
