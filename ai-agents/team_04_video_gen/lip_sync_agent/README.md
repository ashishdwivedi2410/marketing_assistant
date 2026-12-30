# Lip Sync agent

Team 04 Video Gen · step 5 of 5 · model: none · non-critical

Makes sure the presenter's mouth matches the voiceover.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `avatar_clip` | Presenter video file and where it came from (HeyGen, your footage, or reused), or None | AI Avatar |
| `voice_track` | Voiceover audio file (MP3 or WAV), its length in seconds, which provider made it, and a fingerprint (sha1) | Voice |

## Writes

| Key | What it is |
| --- | --- |
| `synced_clip` | Presenter video with lips matched to the voiceover, or None |

## Connections

- Integrations (backend): `media.lipsync`
- Tools: `storage`
- Runs after: AI Avatar
- Runs in: create

## Notes

- A HeyGen clip made from this exact voiceover already matches, so it passes through (the fingerprints match).
- Your own footage, or a HeyGen clip kept from before a fix, goes through Sync (`SYNC_API_KEY`, model `SYNC_MODEL`, default sync-3).
- Sync fetches both files by link, so it needs S3. If Sync isn't set up or fails, the clip passes through and the note says why.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
