# Team 02 Competitor

Learns from what's working for competitors right now. Ends with `winning_formats`.

| Step | Agent | Does | Model |
| --- | --- | --- | --- |
| 1 | Tracker | Competitors' latest posts with their numbers (YouTube) | none |
| 2 | 24h Watch | Views per hour for YouTube posts, and competitors' X posts, from the last 24 hours | grok (X search) |
| 3 | Views | Posts with 2x+ the account's usual views, plus the fastest starters | none |
| 4 | Viral Pick | Up to 3 hits worth reacting to, and why they worked | claude → gpt |
| 5 | Format | The winning length, hook type, structure and look | gemini → gpt |

They run in a line, one after another. All five are non-critical: with no competitors set, Format still gives a sensible default (marked `"basis": "assumed"`).

Set competitors when creating a job: `"inputs": {"competitor_accounts": {"youtube": ["UC..."]}}`. Only YouTube is tracked, because other platforms' official APIs don't share other accounts' posts.
