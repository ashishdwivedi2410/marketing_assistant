"""Connect file for the Fixes agent (Team 06 Approval). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "fixes_agent",
    "name": "Fixes",
    "team": "team_06_approval",
    "order": 2,
    "llm": {"uses_llm": True, "kind": "text", "provider": "claude", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 1200},
    "integrations": [],
    "tools": [],
    "reads": ["reviewer_notes", "script_final", "post_caption", "scene_plan"],
    "optional_reads": [],
    "writes": ["fix_plan"],
    "depends_on": [],
    "runs_in": ["fix"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
