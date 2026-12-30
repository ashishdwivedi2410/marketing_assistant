"""Connect file for the Desk agent (Team 06 Approval). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "desk_agent",
    "name": "Desk",
    "team": "team_06_approval",
    "order": 1,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": [],
    "tools": [],
    "reads": ["final_video", "cover_options", "post_title", "post_caption", "hashtags", "fact_check_report", "schedule", "platforms"],
    "optional_reads": [],
    "writes": ["approval_status", "review_package"],
    "depends_on": ["schedule_agent"],
    "runs_in": ["create", "fix"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": True,  # the pipeline stops here until a person approves
}
