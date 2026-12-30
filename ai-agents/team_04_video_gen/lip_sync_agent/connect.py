"""Connect file for the Lip Sync agent (Team 04 Video Gen). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "lip_sync_agent",
    "name": "Lip Sync",
    "team": "team_04_video_gen",
    "order": 5,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": ["media.lipsync"],
    "tools": ["storage"],
    "reads": ["avatar_clip", "voice_track"],
    "optional_reads": [],
    "writes": ["synced_clip"],
    "depends_on": ["ai_avatar_agent"],
    "runs_in": ["create"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
