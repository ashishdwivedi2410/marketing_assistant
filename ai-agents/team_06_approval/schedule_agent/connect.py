"""Connect file for the Schedule agent (Team 06 Approval). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "schedule_agent",
    "name": "Schedule",
    "team": "team_06_approval",
    "order": 3,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": [],
    "tools": [],
    "reads": ["platforms", "timezone", "brand_profile", "performance_history"],
    "optional_reads": [],
    "writes": ["schedule"],
    "depends_on": [],
    "runs_in": ["create", "fix"],  # runs before review so the reviewer sees the posting times
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
