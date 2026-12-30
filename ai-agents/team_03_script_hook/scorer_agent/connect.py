"""Connect file for the Scorer agent (Team 03 Script & Hook). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "scorer_agent",
    "name": "Scorer",
    "team": "team_03_script_hook",
    "order": 4,
    "llm": {"uses_llm": True, "kind": "text", "provider": "claude", "fallback": "gemini",
            "model": None, "temperature": None, "max_tokens": 1200},
    "integrations": [],
    "tools": [],
    "reads": ["script_draft", "hook_options", "style_guide", "performance_history"],
    "optional_reads": [],
    "writes": ["script_score", "chosen_hook"],
    "depends_on": ["hooks_agent"],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": "writer_agent",  # below the pass score -> Writer, Hooks, Scorer again (max 2 times)
    "human_in_loop": False,
}
