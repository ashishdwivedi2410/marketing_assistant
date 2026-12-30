# Scorer agent

Team 03 Script & Hook · step 4 of 5 · model: text: `claude`, falling back to `gemini` · critical

Scores the script and hooks out of 10 like a tough editor, picks the best hook, and sends weak drafts back.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `script_draft` | Topic, title and voiceover script | Writer |
| `hook_options` | 5-8 alternative opening lines with their type | Hooks |
| `style_guide` | Brand voice: tone words, do/don't rules, vocabulary, example lines | Style |
| `performance_history` | Metrics of past posts (loaded from the backend on every run) | backend (past post metrics) |

## Writes

| Key | What it is |
| --- | --- |
| `script_score` | Score out of 10, passed (7+), and specific feedback |
| `chosen_hook` | The opening line the Scorer picked |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: Hooks
- Runs in: create

## Notes

- Below 7/10, Writer, Hooks and Scorer run again (`loop_back_to`), at most 2 more times.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
