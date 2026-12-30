# Ranker agent

Team 01 Researcher · step 5 of 5 · model: text: `claude`, falling back to `gpt` · critical

Weighs all the research and the brand's past results, ranks the best topics, and picks the one to make.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `topic` | The topic the user picked, if any (else the Researcher picks one) | job input |
| `niche` | The workspace's subject and audience | job input |
| `trend_candidates` | Rising topics with a trend score (1-10), why they're rising, and source URLs | Trends |
| `reddit_insights` | Questions, pain points, debates and video ideas from Reddit, plus the top threads | Reddit |
| `youtube_insights` | Patterns, title formulas, typical length and gaps from top recent videos, plus the real stats | YouTube |
| `keywords` | Search keywords and hashtags per topic, and the brand site's top searches | Keywords |
| `performance_history` | Metrics of past posts (loaded from the backend on every run) | backend (past post metrics) |

## Writes

| Key | What it is |
| --- | --- |
| `ranked_topics` | Top 5 topics with score, reason and our angle; the first one gets made |

## Connections

- Integrations (backend): none
- Tools: none
- Runs after: Trends, Reddit, YouTube, Keywords
- Runs in: create

## Notes

- If the user gave the job a topic, it always comes first; research only shapes its angle.
- Critical: if there's no topic at all, the run stops here.
- Critical: if it fails, the run stops and the job is marked failed (work so far is kept).
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
