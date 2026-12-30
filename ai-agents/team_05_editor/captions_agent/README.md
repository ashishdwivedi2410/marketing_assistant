# Captions agent

Team 05 Editor · step 2 of 5 · model: none · critical

Burns big captions into the video, 3 words at a time, in sync with the voice.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `rough_cut` | All scenes cut together over the voiceover (1080x1920) | Cuts |
| `voice_track` | Voiceover audio file (MP3 or WAV), its length in seconds, which provider made it, and a fingerprint (sha1) | Voice |
| `script_final` | Title, hook, checked script, and full_text (hook + script) for the voiceover | Fact Check |
| `fix_plan` | Agents to re-run and what each should change | Fixes |

Optional reads (used when present): `fix_plan`.

## Writes

| Key | What it is |
| --- | --- |
| `transcript` | Voiceover text with word timings (transcribed or estimated) |
| `captioned_cut` | Rough cut with big burned-in captions |

## Connections

- Integrations (backend): `media.transcribe`
- Tools: `ffmpeg`, `storage`
- Runs after: Cuts
- Runs in: create

## Notes

- Word timings come from transcription (`OPENAI_TRANSCRIBE_MODEL`); without it they're estimated from the script.
- Font from `brand_profile.font`.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `README.md`: this file
