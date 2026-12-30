"""Connect file for the Uploader agent (Team 06 Approval). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "uploader_agent",
    "name": "Uploader",
    "team": "team_06_approval",
    "order": 4,
    "llm": {"uses_llm": False, "kind": None, "provider": None, "fallback": None, "model": None, "temperature": None},
    "integrations": ["social.*"],  # every platform on the job
    "tools": ["publish"],
    "reads": ["schedule", "platforms", "final_video"],
    "optional_reads": ["post_ids", "publish_errors"],  # so a resumed run never posts twice
    "writes": ["post_ids", "publish_errors"],
    "depends_on": [],
    "runs_in": ["publish"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
