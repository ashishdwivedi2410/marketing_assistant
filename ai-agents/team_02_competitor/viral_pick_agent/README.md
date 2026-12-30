# Viral Pick agent

Team 02 Competitor · step 4 of 5 · model: text: `claude`, falling back to `gpt` · non-critical

Chooses up to 3 competitor hits worth reacting to, explains why each worked, and suggests our own angle.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `competitor_outliers` | Competitor posts with 2x+ their usual views, or the fastest starters | Views |
| `ranked_topics` | Top 5 topics with score, reason and our angle; the first one gets made | Ranker |

## Writes

| Key | What it is |
| --- | --- |
| `viral_picks` | Up to 3 competitor hits worth reacting to: why they worked, how to adapt |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: Views
- Runs in: create

## Notes

- Only keeps picks that point at a real post from the list, so the model can't invent one.
- Skips the model call when there are no outliers.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
