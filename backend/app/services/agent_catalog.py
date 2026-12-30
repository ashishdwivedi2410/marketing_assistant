"""The 30 agents and their default model choice.

This mirrors the agents' connect.py files so the backend can validate and
show agents before the ai-agents folder exists. Once ai-agents is built, its
registry becomes the source and this list is checked against it in tests.

kind: which type of model the agent uses ("text", "image", "video"), or None
for agents that only run tools and APIs.
"""

from __future__ import annotations

from typing import Any

TEAMS = {
    "team_01_researcher": "01 Researcher",
    "team_02_competitor": "02 Competitor",
    "team_03_script_hook": "03 Script & Hook",
    "team_04_video_gen": "04 Video Gen",
    "team_05_editor": "05 Editor",
    "team_06_approval": "06 Approval",
}

# (key, name, team, kind, provider, fallback)
_AGENTS: list[tuple[str, str, str, str | None, str | None, str | None]] = [
    ("trends_agent", "Trends", "team_01_researcher", "text", "grok", "perplexity"),
    ("reddit_agent", "Reddit", "team_01_researcher", "text", "gemini", "gpt"),
    ("youtube_agent", "YouTube", "team_01_researcher", "text", "gemini", "gpt"),
    ("keywords_agent", "Keywords", "team_01_researcher", "text", "perplexity", "gemini"),
    ("ranker_agent", "Ranker", "team_01_researcher", "text", "claude", "gpt"),
    ("tracker_agent", "Tracker", "team_02_competitor", None, None, None),
    ("watch_24h_agent", "24h Watch", "team_02_competitor", "text", "grok", None),
    ("views_agent", "Views", "team_02_competitor", None, None, None),
    ("viral_pick_agent", "Viral Pick", "team_02_competitor", "text", "claude", "gpt"),
    ("format_agent", "Format", "team_02_competitor", "text", "gemini", "gpt"),
    ("style_agent", "Style", "team_03_script_hook", "text", "claude", "gpt"),
    ("writer_agent", "Writer", "team_03_script_hook", "text", "claude", "gpt"),
    ("hooks_agent", "Hooks", "team_03_script_hook", "text", "gpt", "claude"),
    ("scorer_agent", "Scorer", "team_03_script_hook", "text", "claude", "gemini"),
    ("fact_check_agent", "Fact Check", "team_03_script_hook", "text", "perplexity", "gpt"),
    ("ai_avatar_agent", "AI Avatar", "team_04_video_gen", None, None, None),
    ("voice_agent", "Voice", "team_04_video_gen", None, None, None),
    ("scenes_agent", "Scenes", "team_04_video_gen", "text", "claude", "gpt"),
    ("broll_agent", "B-Roll", "team_04_video_gen", "video", "kling", "runway"),
    ("lip_sync_agent", "Lip Sync", "team_04_video_gen", None, None, None),
    ("cuts_agent", "Cuts", "team_05_editor", None, None, None),
    ("captions_agent", "Captions", "team_05_editor", None, None, None),
    ("motion_agent", "Motion", "team_05_editor", None, None, None),
    ("sound_agent", "Sound", "team_05_editor", None, None, None),
    ("cover_agent", "Cover", "team_05_editor", "image", "gpt-image", "gemini-image"),
    ("desk_agent", "Desk", "team_06_approval", None, None, None),
    ("fixes_agent", "Fixes", "team_06_approval", "text", "claude", "gpt"),
    ("schedule_agent", "Schedule", "team_06_approval", None, None, None),
    ("uploader_agent", "Uploader", "team_06_approval", None, None, None),
    ("analytics_agent", "Analytics", "team_06_approval", "text", "gemini", "gpt"),
]

AGENTS: dict[str, dict[str, Any]] = {
    key: {
        "key": key,
        "name": name,
        "team": team,
        "team_name": TEAMS[team],
        "kind": kind,
        "uses_llm": kind is not None,
        "default": {"provider": provider, "fallback": fallback} if kind else None,
    }
    for key, name, team, kind, provider, fallback in _AGENTS
}


def get_agent(key: str) -> dict[str, Any] | None:
    return AGENTS.get(key)
