"""Team 05 Editor: edits the footage into the finished video.

Cuts -> Captions -> Motion -> Sound, while Cover runs at the same time as Cuts.
"""

from typing import Any

TEAM = "team_05_editor"
AGENTS = ["cuts_agent", "captions_agent", "motion_agent", "sound_agent", "cover_agent"]


async def run(ctx: Any, phase: str = "create") -> None:
    """Run just this team (handy for testing it on its own)."""
    from core.registry import load_agents
    from orchestrator.graph import PipelineGraph

    await PipelineGraph(load_agents()).run_team(ctx, TEAM, phase=phase)
