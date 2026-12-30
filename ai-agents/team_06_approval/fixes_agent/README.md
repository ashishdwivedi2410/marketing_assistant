# Fixes agent

Team 06 Approval · step 2 of 5 · model: text: `claude`, falling back to `gpt` · critical

Turns the reviewer's notes into a plan: which agents to re-run, and what each should change.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `reviewer_notes` | What the reviewer wants changed | backend (Approval Desk) |
| `script_final` | Title, hook, checked script, and full_text (hook + script) for the voiceover | Fact Check |
| `post_caption` | Post caption | Writer |
| `scene_plan` | Timed scenes: id, voiceover words, shot (avatar/broll/text), footage query, on-screen text | Scenes |

## Writes

| Key | What it is |
| --- | --- |
| `fix_plan` | Agents to re-run and what each should change |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: nothing in its team (starts first)
- Runs in: fix

## Notes

- The orchestrator re-runs those agents plus everything that depends on them, then sends the post back to the Desk.
- Only agents in teams 03-05 can be re-run; unknown names are dropped, and with no usable plan it re-runs the Writer.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
