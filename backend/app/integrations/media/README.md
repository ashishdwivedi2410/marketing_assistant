# media

Tools the Video Gen and Editor teams use.

| File | Status | Used by | Setup |
| --- | --- | --- | --- |
| `voice.py` | Built: ElevenLabs text-to-speech (MP3). OpenAI is the backup when ElevenLabs has no key or fails: it uses OpenAI's Realtime API (the older speech models shut down on 6 January 2027) and returns WAV | Voice agent | `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL`; backup: `OPENAI_API_KEY`, `OPENAI_VOICE` (default marin), `OPENAI_VOICE_MODEL` |
| `stock_footage.py` | Built: Pexels video search (portrait by default) | B-Roll agent | `PEXELS_API_KEY` |
| `transcribe.py` | Built: OpenAI speech-to-text with word timings | Captions agent | `OPENAI_API_KEY`, `OPENAI_TRANSCRIBE_MODEL` (a model that returns word timestamps) |
| `avatar.py` | Built: HeyGen renders a 9:16 presenter speaking our voiceover. The audio goes by public link, or is uploaded to HeyGen when S3 isn't set up | AI Avatar agent | `HEYGEN_API_KEY`, `HEYGEN_AVATAR_ID`, optional `HEYGEN_ENGINE`, `HEYGEN_RESOLUTION` |
| `lipsync.py` | Built: Sync (sync.so) matches a video's lips to a new voiceover. Used for your own presenter footage, and when a fix reuses the last HeyGen clip with a new voice | Lip Sync agent | `SYNC_API_KEY`, `SYNC_MODEL` (default sync-3), `SYNC_MODE`. Needs S3: Sync fetches both files by link |

Generated video (Runway, Veo, Kling) lives in `app/llm/providers/video/`, not here.

OpenAI asks apps to tell viewers when a voice is AI-generated. Instagram posts are already labelled AI-generated; on other platforms, say so in the caption.
