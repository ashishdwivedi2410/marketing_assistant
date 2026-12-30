# Voice agent

Team 04 Video Gen · step 2 of 5 · model: none · critical

Records the voiceover for the final script (through the backend) and measures its length.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `script_final` | Title, hook, checked script, and full_text (hook + script) for the voiceover | Fact Check |
| `brand_profile` | Brand name, tone, do/don't list, voice_id, music_url, post_immediately, avatar_id (HeyGen presenter), presenter_video_url (your own talking footage) | job input |

## Writes

| Key | What it is |
| --- | --- |
| `voice_track` | Voiceover audio file (MP3 or WAV), its length in seconds, which provider made it, and a fingerprint (sha1) |

## Connections

- Integrations (backend): `media.voice`
- Tools: `ffmpeg`, `storage`
- Runs after: nothing in its team (starts first)
- Runs in: create

## Notes

- ElevenLabs first. OpenAI is the backup when ElevenLabs isn't set up or fails (`OPENAI_VOICE`, default marin); its file is WAV instead of MP3.
- Use `brand_profile.voice_id` to pick an ElevenLabs voice; otherwise the backend's `ELEVENLABS_VOICE_ID`.
- The track gets a fingerprint (`sha1`) so Lip Sync can tell whether a presenter clip was made from this exact recording.
- Critical: no voice, no video.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
