"""Connect file for the Cuts agent (Team 05 Editor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "cuts_agent",
    "name": "Cuts",
    "team": "team_05_editor",
    "order": 1,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": [],
    "tools": ["ffmpeg", "storage"],
    "reads": ["scene_plan", "broll_clips", "synced_clip", "voice_track"],
    "optional_reads": [],
    "writes": ["rough_cut"],
    "depends_on": [],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
