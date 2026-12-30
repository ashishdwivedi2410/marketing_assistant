# Fact Check agent

Team 03 Script & Hook · step 5 of 5 · model: text: `perplexity`, falling back to `gpt` · critical

Checks every factual claim against live web sources and corrects, softens or removes what isn't supported.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `script_draft` | Topic, title and voiceover script | Writer |
| `chosen_hook` | The opening line the Scorer picked | Scorer |

## Writes

| Key | What it is |
| --- | --- |
| `fact_check_report` | Each claim with its verdict and source |
| `script_final` | Title, hook, checked script, and full_text (hook + script) for the voiceover |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: Scorer
- Runs in: create

## Notes

- Keeps the script's wording except where a claim changes.
- Flagged claims are shown to the reviewer on the Approval Desk.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
