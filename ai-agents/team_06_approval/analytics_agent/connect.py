"""Connect file for the Analytics agent (Team 06 Approval). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "analytics_agent",
    "name": "Analytics",
    "team": "team_06_approval",
    "order": 5,
    "llm": {"uses_llm": True, "kind": "text", "provider": "gemini", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 1200},
    "integrations": ["social.*"],
    "tools": [],
    "reads": ["post_ids", "performance_history"],
    "optional_reads": [],
    "writes": ["performance"],
    "depends_on": ["uploader_agent"],
    "runs_in": ["publish"],
    "critical": False,
    "loop_back_to": None,
    "human_in_loop": False,
}
