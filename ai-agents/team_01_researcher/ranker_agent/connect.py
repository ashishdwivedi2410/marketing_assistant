"""Connect file for the Ranker agent (Team 01 Researcher). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "ranker_agent",
    "name": "Ranker",
    "team": "team_01_researcher",
    "order": 5,
    "llm": {"uses_llm": True, "kind": "text", "provider": "claude", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 1500},
    "integrations": [],
    "tools": [],
    "reads": ["topic", "niche", "trend_candidates", "reddit_insights", "youtube_insights", "keywords", "performance_history"],
    "optional_reads": [],
    "writes": ["ranked_topics"],
    "depends_on": ["trends_agent", "reddit_agent", "youtube_agent", "keywords_agent"],
    "runs_in": ["create"],
    "critical": True,  # the Writer needs a topic
    "loop_back_to": None,
    "human_in_loop": False,
}
