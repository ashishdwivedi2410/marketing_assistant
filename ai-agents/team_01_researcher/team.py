"""Team 01 Researcher: finds what to post about.

Trends, Reddit and YouTube run at the same time; Keywords waits for Trends;
Ranker waits for all four and picks the topic.
"""

from typing import Any

TEAM = "team_01_researcher"
AGENTS = ["trends_agent", "reddit_agent", "youtube_agent", "keywords_agent", "ranker_agent"]


async def run(ctx: Any, phase: str = "create") -> None:
    """Run just this team (handy for testing it on its own)."""
    from core.registry import load_agents
    from orchestrator.graph import PipelineGraph

    await PipelineGraph(load_agents()).run_team(ctx, TEAM, phase=phase)
