"""Connect file for the Writer agent (Team 03 Script & Hook). Field reference: ai-agents/core/README.md"""

CONNECT = {
    "agent": "writer_agent",
    "name": "Writer",
    "team": "team_03_script_hook",
    "order": 2,
    "llm": {"uses_llm": True, "kind": "text", "provider": "claude", "fallback": "gpt",
            "model": None, "temperature": None, "max_tokens": 2500},
    "integrations": [],
    "tools": [],
    "reads": ["topic", "ranked_topics", "viral_picks", "winning_formats", "style_guide", "keywords"],
    # fix_plan / reviewer_notes: on a fix run; script_score: when the Scorer sends it back
    "optional_reads": ["fix_plan", "reviewer_notes", "script_score"],
    "writes": ["script_draft", "post_title", "post_caption", "hashtags"],
    "depends_on": ["style_agent"],
    "runs_in": ["create"],
    "critical": True,
    "loop_back_to": None,
    "human_in_loop": False,
}
