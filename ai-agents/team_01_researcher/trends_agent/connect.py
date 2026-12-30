"""Connect file for the Trends agent (Team 01 Researcher).

Wires the agent into the system: its model, the integrations and tools it
uses, what it reads and writes in the pipeline state, and what must run first.
Field reference: ai-agents/core/README.md
"""

CONNECT = {
    "agent": "trends_agent",
    "name": "Trends",
    "team": "team_01_researcher",
    "order": 1,
    # Model. Users can change provider/model per workspace on the Settings page.
    "llm": {"uses_llm": True, "kind": "text", "provider": "grok", "fallback": "perplexity",
            "model": None, "temperature": None, "max_tokens": 1800,
            "cache_hours": 6},  # the same inputs reuse the last answer for this long
    "integrations": [],
    "tools": [],
    "reads": ["niche", "region", "topic"],
    "optional_reads": [],
    "writes": ["trend_candidates"],
    "depends_on": [],
    "runs_in": ["create"],
    "critical": False,  # research is helpful, not required
    "loop_back_to": None,
    "human_in_loop": False,
}
