"""Connect file for the YouTube agent (Team 01 Researcher). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "youtube_agent",
    "name": "YouTube",
    "team": "team_01_researcher",
    "order": 3,
    "llm": {"uses_llm": True, "kind": "text", "provider": "gemini", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 1500,
            "cache_hours": 6},  # the same inputs reuse the last answer for this long
    "integrations": ["social.youtube"],
    "tools": [],
    "reads": ["niche", "region"],
    "optional_reads": [],
    "writes": ["youtube_insights"],
    "depends_on": [],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
