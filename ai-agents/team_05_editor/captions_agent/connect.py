"""Connect file for the Captions agent (Team 05 Editor). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "captions_agent",
    "name": "Captions",
    "team": "team_05_editor",
    "order": 2,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": ["media.transcribe"],
    "tools": ["ffmpeg", "storage"],
    "reads": ["rough_cut", "voice_track", "script_final"],
    "optional_reads": ["fix_plan"],
    "writes": ["transcript", "captioned_cut"],
    "depends_on": ["cuts_agent"],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
