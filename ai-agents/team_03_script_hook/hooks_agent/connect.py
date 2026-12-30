"""Connect file for the Hooks agent (Team 03 Script & Hook). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "hooks_agent",
    "name": "Hooks",
    "team": "team_03_script_hook",
    "order": 3,
    "llm": {"uses_llm": True, "kind": "text", "provider": "gpt", "fallback": "claude",
            "model": None, "temperature": None, "max_tokens": 1200},
    "integrations": [],
    "tools": [],
    "reads": ["script_draft", "style_guide", "winning_formats"],
    "optional_reads": ["fix_plan"],
    "writes": ["hook_options"],
    "depends_on": ["writer_agent"],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
