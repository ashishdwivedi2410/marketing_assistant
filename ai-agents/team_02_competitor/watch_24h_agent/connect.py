"""Connect file for the 24h Watch agent (Team 02 Competitor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "watch_24h_agent",
    "name": "24h Watch",
    "team": "team_02_competitor",
    "order": 2,
    # Grok reads competitors' X posts with live X search. Only X can do that, so there's no fallback.
    "llm": {"uses_llm": True, "kind": "text", "provider": "grok", "fallback": None,
            "model": None, "temperature": None, "max_tokens": 2500},
    "integrations": [],
    "tools": [],
    "reads": ["competitor_posts"],
    "optional_reads": ["competitor_accounts"],
    "writes": ["competitor_velocity", "competitor_x_posts"],
    "depends_on": ["tracker_agent"],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
