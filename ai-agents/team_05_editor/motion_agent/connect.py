"""Connect file for the Motion agent (Team 05 Editor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "motion_agent",
    "name": "Motion",
    "team": "team_05_editor",
    "order": 3,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": [],
    "tools": ["ffmpeg", "storage"],
    "reads": ["captioned_cut", "scene_plan"],
    "optional_reads": [],
    "writes": ["motion_cut"],
    "depends_on": ["captions_agent"],
    "runs_in": ["create"],
    "critical": False,  # if it fails, Sound uses the captioned cut
    "loop_back_to": None,
    "human_in_loop": False,
}
