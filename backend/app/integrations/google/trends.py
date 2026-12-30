"""Google Trends: planned.

Google Trends has no generally available public API to build on yet, so the
Trends agent uses Perplexity (live web search with sources) by default.
When an official API is available to your account, implement it here.
"""

from app.integrations.base import Integration, PlannedMixin


class GoogleTrends(PlannedMixin, Integration):
    name = "google.trends"
    display_name = "Google Trends"
    auth = "app"
    docs_url = "https://trends.google.com"
