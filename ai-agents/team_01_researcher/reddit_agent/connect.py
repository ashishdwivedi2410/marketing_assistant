"""Connect file for the Reddit agent (Team 01 Researcher). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "reddit_agent",
    "name": "Reddit",
    "team": "team_01_researcher",
    "order": 2,
    "llm": {"uses_llm": True, "kind": "text", "provider": "gemini", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 1500,
            "cache_hours": 6},  # the same inputs reuse the last answer for this long
    "integrations": ["sources.reddit"],
    "tools": [],
    "reads": ["niche", "subreddits"],
    "optional_reads": [],
    "writes": ["reddit_insights"],
    "depends_on": [],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
