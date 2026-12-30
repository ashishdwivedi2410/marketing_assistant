"""Connect file for the Views agent (Team 02 Competitor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "views_agent",
    "name": "Views",
    "team": "team_02_competitor",
    "order": 3,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": [],
    "tools": [],
    "reads": ["competitor_posts", "competitor_velocity"],
    "optional_reads": [],
    "writes": ["competitor_outliers"],
    "depends_on": ["watch_24h_agent"],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
