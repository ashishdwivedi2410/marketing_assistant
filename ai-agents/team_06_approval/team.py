"""Team 06 Approval: human review, then posting and tracking.

Its agents run at different moments ("runs_in" in each connect.py):
  create / fix   Schedule -> Desk (then the pipeline waits for a person)
  fix            Fixes first, when the reviewer asked for changes
  publish        Uploader -> Analytics, after approval
"""

from typing import Any

TEAM = "team_06_approval"
AGENTS = ["desk_agent", "fixes_agent", "schedule_agent", "uploader_agent", "analytics_agent"]


async def run(ctx: Any, phase: str = "create") -> None:
    """Run this team's agents for one phase: "create", "fix" or "publish"."""
    from core.registry import load_agents
    from orchestrator.graph import PipelineGraph

    await PipelineGraph(load_agents()).run_team(ctx, TEAM, phase=phase)
