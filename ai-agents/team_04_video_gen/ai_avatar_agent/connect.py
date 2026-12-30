"""Connect file for the AI Avatar agent (Team 04 Video Gen). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "ai_avatar_agent",
    "name": "AI Avatar",
    "team": "team_04_video_gen",
    "order": 1,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    # HeyGen renders the presenter. Sync (media.lipsync) decides whether a clip can be reused or footage used.
    "integrations": ["media.avatar", "media.lipsync"],
    "tools": ["storage"],
    "reads": ["scene_plan", "voice_track", "brand_profile"],
    "optional_reads": ["avatar_clip"],  # the clip from the last run, reused on a fix when only the voice changed
    "writes": ["avatar_clip"],
    "depends_on": ["scenes_agent", "voice_agent"],
    "runs_in": ["create"],
    "critical": False,  # without an avatar, every scene uses B-roll
    "loop_back_to": None,
    "human_in_loop": False,
}
