"""Connect file for the Sound agent (Team 05 Editor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "sound_agent",
    "name": "Sound",
    "team": "team_05_editor",
    "order": 4,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": [],
    "tools": ["ffmpeg", "storage"],
    "reads": ["motion_cut", "captioned_cut", "music_url", "brand_profile"],
    "optional_reads": [],
    "writes": ["final_video"],
    "depends_on": ["motion_agent"],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
