# Keywords agent

Team 01 Researcher · step 4 of 5 · model: text: `perplexity`, falling back to `gemini` · non-critical

Gives search keywords and hashtags for each rising topic, and adds the searches that already bring people to the brand's site.

## Reads

| Key | What it is | Comes from |
| --- | --- | --- |
| `niche` | The workspace's subject and audience | job input |
| `trend_candidates` | Rising topics with a trend score (1-10), why they're rising, and source URLs | Trends |
| `site_url` | The brand's website in Search Console, for the Keywords agent | job input |

## Writes

| Key | What it is |
| --- | --- |
| `keywords` | Search keywords and hashtags per topic, and the brand site's top searches |

## Connections

- Integrations (backend): `google.search_console`
- Tools: none
- Runs after: Trends
- Runs in: create

## Notes

- Uses Search Console only when the job has a `site_url` and Search Console is connected.
- Reuses its answer for the same inputs for 12 hours (the backend's Redis cache), so repeat research costs nothing. Set by `cache_hours` in `connect.py`.
- Non-critical: if it fails, its outputs are set to empty and the pipeline continues.
- Change its model on the Settings page, or the default in `connect.py`.

## Files

- `connect.py`: its model, integrations, tools, reads and writes (read by the orchestrator)
- `agent.py`: what it does
- `prompt.md`: the prompt it sends to its model
- `README.md`: this file
