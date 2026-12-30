# Format agent

Team 02 Competitor · step 5 of 5 · model: text: `gemini`, falling back to `gpt` · non-critical

Describes the winning video format: length, hook type, beat order, visual style, caption style.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `viral_picks` | Up to 3 competitor hits worth reacting to: why they worked, how to adapt | Viral Pick |
| `youtube_insights` | Patterns, title formulas, typical length and gaps from top recent videos, plus the real stats | YouTube |

## Writes

| Key | What it is |
| --- | --- |
| `winning_formats` | Length, hook type, beat structure, visual and caption style that's winning |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: Viral Pick
- Runs in: create

## Notes

- Length is kept between 15 and 90 seconds.
- `basis` says where it came from: competitors, YouTube, or assumed (no data).
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
