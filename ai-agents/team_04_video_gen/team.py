"""Team 04 Video Gen: turns the script into raw footage and audio.

Scenes and Voice run at the same time; AI Avatar waits for both; B-Roll and
Lip Sync wait for AI Avatar.
"""

from typing import Any

TEAM = "team_04_video_gen"
AGENTS = ["ai_avatar_agent", "voice_agent", "scenes_agent", "broll_agent", "lip_sync_agent"]


async def run(ctx: Any, phase: str = "create") -> None:
    """Run just this team (handy for testing it on its own)."""
    from core.registry import load_agents
    from orchestrator.graph import PipelineGraph

    await PipelineGraph(load_agents()).run_team(ctx, TEAM, phase=phase)
