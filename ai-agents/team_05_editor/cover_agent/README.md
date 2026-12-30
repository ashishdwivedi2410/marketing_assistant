# Cover agent

Team 05 Editor · step 5 of 5 · model: image: `gpt-image`, falling back to `gemini-image` · non-critical

Creates a cover / thumbnail with GPT Image (falling back to Gemini Image).

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `script_final` | Title, hook, checked script, and full_text (hook + script) for the voiceover | Fact Check |
| `chosen_hook` | The opening line the Scorer picked | Scorer |
| `style_guide` | Brand voice: tone words, do/don't rules, vocabulary, example lines | Style |
| `post_title` | Post title (under 100 characters) | Writer |
| `fix_plan` | Agents to re-run and what each should change | Fixes |

Optional reads (used when present): `fix_plan`.

## Writes

| Key | What it is |
| --- | --- |
| `cover_options` | Cover / thumbnail image files with their title text |

## Connections

- Integrations (backend): none
- Tools: `storage`
- Runs after: nothing in its team (starts first)
- Runs in: create

## Notes

- `prompt.md` holds the image prompt. Non-critical: platforms pick a frame if there's no cover.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
