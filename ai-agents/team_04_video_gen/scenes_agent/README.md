# Scenes agent

Team 04 Video Gen · step 3 of 5 · model: text: `claude`, falling back to `gpt` · critical

Splits the script into timed scenes and picks a shot for each: avatar, B-roll, or a text card.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `script_final` | Title, hook, checked script, and full_text (hook + script) for the voiceover | Fact Check |
| `winning_formats` | Length, hook type, beat structure, visual and caption style that's winning | Format |
| `fix_plan` | Agents to re-run and what each should change | Fixes |

Optional reads (used when present): `fix_plan`.

## Writes

| Key | What it is |
| --- | --- |
| `scene_plan` | Timed scenes: id, voiceover words, shot (avatar/broll/text), footage query, on-screen text |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: nothing in its team (starts first)
- Runs in: create

## Notes

- Times come from word counts (2.5 words per second); the Cuts agent stretches them to the real voiceover length.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
