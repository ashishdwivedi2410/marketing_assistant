"""Connect file for the Fact Check agent (Team 03 Script & Hook). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "fact_check_agent",
    "name": "Fact Check",
    "team": "team_03_script_hook",
    "order": 5,
    "llm": {"uses_llm": True, "kind": "text", "provider": "perplexity", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 2500},
    "integrations": [],
    "tools": [],
    "reads": ["script_draft", "chosen_hook"],
    "optional_reads": [],
    "writes": ["fact_check_report", "script_final"],
    "depends_on": ["scorer_agent"],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
