# Writer agent

Team 03 Script & Hook · step 2 of 5 · model: text: `claude`, falling back to `gpt` · critical

Writes the voiceover script, title, caption and hashtags for the chosen topic, in the brand voice and the winning format.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `topic` | The topic the user picked, if any (else the Researcher picks one) | job input |
| `ranked_topics` | Top 5 topics with score, reason and our angle; the first one gets made | Ranker |
| `viral_picks` | Up to 3 competitor hits worth reacting to: why they worked, how to adapt | Viral Pick |
| `winning_formats` | Length, hook type, beat structure, visual and caption style that's winning | Format |
| `style_guide` | Brand voice: tone words, do/don't rules, vocabulary, example lines | Style |
| `keywords` | Search keywords and hashtags per topic, and the brand site's top searches | Keywords |
| `fix_plan` | Agents to re-run and what each should change | Fixes |
| `reviewer_notes` | What the reviewer wants changed | backend (Approval Desk) |
| `script_score` | Score out of 10, passed (7+), and specific feedback | Scorer |

Optional reads (used when present): `fix_plan`, `reviewer_notes`, `script_score`.

## Writes

| Key | What it is |
| --- | --- |
| `script_draft` | Topic, title and voiceover script |
| `post_title` | Post title (under 100 characters) |
| `post_caption` | Post caption |
| `hashtags` | Up to 15 hashtags |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: Style
- Runs in: create

## Notes

- Length target: format length x 2.5 words per second.
- On a Scorer loop it gets the Scorer's feedback; on a fix run it gets the reviewer's instruction.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
