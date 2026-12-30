# Style agent

Team 03 Script & Hook · step 1 of 5 · model: text: `claude`, falling back to `gpt` · non-critical

Writes the brand voice guide the Writer and Hooks agents follow.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `brand_profile` | Brand name, tone, do/don't list, voice_id, music_url, post_immediately, avatar_id (HeyGen presenter), presenter_video_url (your own talking footage) | job input |
| `past_posts` | The brand's previous post texts, for the Style agent | job input |

## Writes

| Key | What it is |
| --- | --- |
| `style_guide` | Brand voice: tone words, do/don't rules, vocabulary, example lines |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: nothing in its team (starts first)
- Runs in: create

## Notes

- If `brand_profile.style_guide` is already set, it's used as is, with no model call.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
