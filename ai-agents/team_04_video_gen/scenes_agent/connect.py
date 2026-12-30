"""Connect file for the Scenes agent (Team 04 Video Gen). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "scenes_agent",
    "name": "Scenes",
    "team": "team_04_video_gen",
    "order": 3,
    "llm": {"uses_llm": True, "kind": "text", "provider": "claude", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 2500},
    "integrations": [],
    "tools": [],
    "reads": ["script_final", "winning_formats"],
    "optional_reads": ["fix_plan"],
    "writes": ["scene_plan"],
    "depends_on": [],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
