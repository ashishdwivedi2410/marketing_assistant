"""Connect file for the Keywords agent (Team 01 Researcher). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "keywords_agent",
    "name": "Keywords",
    "team": "team_01_researcher",
    "order": 4,
    "llm": {"uses_llm": True, "kind": "text", "provider": "perplexity", "fallback": "gemini",
            "model": None, "temperature": None, "max_tokens": 1500,
            "cache_hours": 12},  # the same inputs reuse the last answer for this long
    "integrations": ["google.search_console"],
    "tools": [],
    "reads": ["niche", "trend_candidates", "site_url"],
    "optional_reads": [],
    "writes": ["keywords"],
    "depends_on": ["trends_agent"],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
