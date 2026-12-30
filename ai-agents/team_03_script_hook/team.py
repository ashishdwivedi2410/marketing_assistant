"""Team 03 Script & Hook: writes and checks the words.

Style -> Writer -> Hooks -> Scorer -> Fact Check. If the Scorer gives less
than 7/10, Writer, Hooks and Scorer run again (at most twice).
"""

from typing import Any

TEAM = "team_03_script_hook"
AGENTS = ["style_agent", "writer_agent", "hooks_agent", "scorer_agent", "fact_check_agent"]


async def run(ctx: Any, phase: str = "create") -> None:
    """Run just this team (handy for testing it on its own)."""
    from core.registry import load_agents
    from orchestrator.graph import PipelineGraph

    await PipelineGraph(load_agents()).run_team(ctx, TEAM, phase=phase)
