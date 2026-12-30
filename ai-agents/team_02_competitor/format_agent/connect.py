"""Connect file for the Format agent (Team 02 Competitor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "format_agent",
    "name": "Format",
    "team": "team_02_competitor",
    "order": 5,
    "llm": {"uses_llm": True, "kind": "text", "provider": "gemini", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 1200},
    "integrations": [],
    "tools": [],
    "reads": ["viral_picks", "youtube_insights"],
    "optional_reads": [],
    "writes": ["winning_formats"],
    "depends_on": ["viral_pick_agent"],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
