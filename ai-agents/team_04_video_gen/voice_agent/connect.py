"""Connect file for the Voice agent (Team 04 Video Gen). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "voice_agent",
    "name": "Voice",
    "team": "team_04_video_gen",
    "order": 2,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": ["media.voice"],
    "tools": ["ffmpeg", "storage"],
    "reads": ["script_final", "brand_profile"],
    "optional_reads": [],
    "writes": ["voice_track"],
    "depends_on": [],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
