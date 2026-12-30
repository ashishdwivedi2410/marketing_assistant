"""Team 02 Competitor: what's working for competitors right now.

Runs in a line: Tracker -> 24h Watch -> Views -> Viral Pick -> Format.
"""

from typing import Any

TEAM = "team_02_competitor"
AGENTS = ["tracker_agent", "watch_24h_agent", "views_agent", "viral_pick_agent", "format_agent"]


async def run(ctx: Any, phase: str = "create") -> None:
    """Run just this team (handy for testing it on its own)."""
    from core.registry import load_agents
    from orchestrator.graph import PipelineGraph

    await PipelineGraph(load_agents()).run_team(ctx, TEAM, phase=phase)
