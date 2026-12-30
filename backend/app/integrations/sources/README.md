# sources

Research sources that don't need a user login.

| File | Methods | Setup |
| --- | --- | --- |
| `reddit.py` | `posts(subreddit, sort="hot"|"new"|"rising"|"top")`, `search(subreddit, query)` | `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, and a descriptive `REDDIT_USER_AGENT` |

Used by the Reddit agent to find what people in the niche ask and complain about. It uses app-only OAuth and caches its token until it expires. Follow Reddit's API terms and rate limits.
