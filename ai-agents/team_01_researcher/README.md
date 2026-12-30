# Team 01 Researcher

Finds what to post about. Ends with `ranked_topics`; the first one gets made.

| Step | Agent | Does | Model | Runs after |
| --- | --- | --- | --- | --- |
| 1 | Trends | Topics rising in the last 7 days, from X posts and the web, with sources | grok → perplexity | starts first |
| 2 | Reddit | What people ask and complain about | gemini → gpt | starts first |
| 3 | YouTube | What's getting views right now, and why | gemini → gpt | starts first |
| 4 | Keywords | Search keywords and hashtags per topic | perplexity → gemini | Trends |
| 5 | Ranker | Scores everything and picks the topic | claude → gpt | all four |

Trends, Reddit and YouTube run at the same time. Only the Ranker is critical: the other four skip themselves or return empty results when their keys or accounts aren't set, and the Ranker works with whatever it has. A topic given on the job always ranks first.

`team.py` runs just this team, for testing.
