# Hooks agent

Team 03 Script & Hook · step 3 of 5 · model: text: `gpt`, falling back to `claude` · critical

Writes 6 alternative opening lines for the first 2-3 seconds, in different styles.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `script_draft` | Topic, title and voiceover script | Writer |
| `style_guide` | Brand voice: tone words, do/don't rules, vocabulary, example lines | Style |
| `winning_formats` | Length, hook type, beat structure, visual and caption style that's winning | Format |
| `fix_plan` | Agents to re-run and what each should change | Fixes |

Optional reads (used when present): `fix_plan`.

## Writes

| Key | What it is |
| --- | --- |
| `hook_options` | 5-8 alternative opening lines with their type |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: Writer
- Runs in: create

## Notes

- Fails if fewer than 3 hooks come back.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
