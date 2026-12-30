"""Connect file for the Tracker agent (Team 02 Competitor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "tracker_agent",
    "name": "Tracker",
    "team": "team_02_competitor",
    "order": 1,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": ["social.youtube"],
    "tools": [],
    "reads": ["competitor_accounts"],
    "optional_reads": [],
    "writes": ["competitor_posts"],
    "depends_on": [],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
