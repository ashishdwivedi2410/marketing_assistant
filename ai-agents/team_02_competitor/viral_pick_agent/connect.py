"""Connect file for the Viral Pick agent (Team 02 Competitor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "viral_pick_agent",
    "name": "Viral Pick",
    "team": "team_02_competitor",
    "order": 4,
    "llm": {"uses_llm": True, "kind": "text", "provider": "claude", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 1500},
    "integrations": [],
    "tools": [],
    "reads": ["competitor_outliers", "ranked_topics"],
    "optional_reads": [],
    "writes": ["viral_picks"],
    "depends_on": ["views_agent"],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
