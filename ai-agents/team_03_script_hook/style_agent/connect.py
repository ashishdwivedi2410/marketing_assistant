"""Connect file for the Style agent (Team 03 Script & Hook). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "style_agent",
    "name": "Style",
    "team": "team_03_script_hook",
    "order": 1,
    "llm": {"uses_llm": True, "kind": "text", "provider": "claude", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 1200},
    "integrations": [],
    "tools": [],
    "reads": ["brand_profile", "past_posts"],
    "optional_reads": [],
    "writes": ["style_guide"],
    "depends_on": [],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
