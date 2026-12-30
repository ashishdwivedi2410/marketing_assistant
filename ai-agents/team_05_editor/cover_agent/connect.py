"""Connect file for the Cover agent (Team 05 Editor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "cover_agent",
    "name": "Cover",
    "team": "team_05_editor",
    "order": 5,
    "llm": {"uses_llm": True, "kind": "image", "provider": "gpt-image", "fallback": "gemini-image",
            "model": None, "temperature": None},
    "integrations": [],
    "tools": ["storage"],
    "reads": ["script_final", "chosen_hook", "style_guide", "post_title"],
    "optional_reads": ["fix_plan"],
    "writes": ["cover_options"],
    "depends_on": [],
    "runs_in": ["create"],
    "critical": False,  # platforms pick a frame if there's no cover
    "loop_back_to": None,
    "human_in_loop": False,
}
