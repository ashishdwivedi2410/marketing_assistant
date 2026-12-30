# google

| File | What it does |
| --- | --- |
| `oauth.py` | Google login (OAuth 2.0) shared by YouTube and Search Console: login URL, code exchange, token refresh. Needs `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. |
| `search_console.py` | `sites()` and `top_queries()`: the searches that bring people to the user's website. Used by the Keywords agent. |
| `trends.py` | Planned. Google Trends has no generally available public API to build on yet, so the Trends agent uses Perplexity by default. |

In Google Cloud: create one OAuth client and enable "YouTube Data API v3" and "Google Search Console API". Add each callback URL (`.../api/integrations/youtube/callback`, `.../api/integrations/search_console/callback`) as an authorized redirect URI.
