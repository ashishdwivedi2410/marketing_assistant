"""Connect file for the B-Roll agent (Team 04 Video Gen). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "broll_agent",
    "name": "B-Roll",
    "team": "team_04_video_gen",
    "order": 4,
    # Video model, used when stock footage has nothing that fits.
    "llm": {"uses_llm": True, "kind": "video", "provider": "kling", "fallback": "runway",
            "model": None, "temperature": None},
    "integrations": ["media.stock_footage"],
    "tools": ["storage"],
    "reads": ["scene_plan", "avatar_clip"],
    "optional_reads": ["fix_plan"],
    "writes": ["broll_clips"],
    "depends_on": ["scenes_agent", "ai_avatar_agent"],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
