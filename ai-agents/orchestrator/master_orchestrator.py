"""The master orchestrator: decides which part of the pipeline to run for a job.

The backend worker calls `run_pipeline(job, services)` (see backend/app/workers/jobs.py).
Which part runs depends on the job state:

  create   new job          -> teams 01-05, then Schedule and Desk      -> "awaiting_approval"
  fix      changes requested -> Fixes, the agents it names + what depends
                               on them, then Schedule and Desk          -> "awaiting_approval"
  publish  approved          -> Uploader, then Analytics                -> "published" / "scheduled"
"""

from __future__ import annotations

import copy
import time
from datetime import datetime, timezone
from typing import Any

from core.base_agent import AgentContext, BaseAgent
from core.llm_client import InProcessLLM, LLMClient
from core.registry import TEAMS, load_agents
from core.tools import Tools
from orchestrator.graph import AgentFailed, PipelineGraph, teams_between
from orchestrator.state import changes, initial_state

FIXABLE_TEAMS = teams_between("team_03_script_hook", "team_05_editor")
_AGENTS: dict[str, BaseAgent] | None = None


def agents() -> dict[str, BaseAgent]:
    global _AGENTS
    if _AGENTS is None:
        _AGENTS = load_agents()
    return _AGENTS


def pick_phase(state: dict[str, Any]) -> str:
    status = state.get("approval_status")
    if status == "approved":
        return "publish"
    if status == "changes_requested":
        return "fix"
    return "create"


async def run_pipeline(
    job: dict[str, Any],
    services: Any = None,
    *,
    llm: LLMClient | None = None,
    tools: Tools | None = None,
    settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tools = tools or Tools(services, job["workspace_id"], job["id"])
    llm = llm or InProcessLLM(services, job["workspace_id"])
    state = initial_state(job, await tools.performance_history())
    before = copy.deepcopy(state)
    ctx = AgentContext(job=job, state=state, llm=llm, tools=tools, settings=settings or {})
    graph = PipelineGraph(agents())
    phase = pick_phase(state)

    try:
        if phase == "publish":
            result = await _publish(graph, ctx)
        elif phase == "fix":
            result = await _fix(graph, ctx)
        else:
            result = await _create(graph, ctx)
    except AgentFailed as exc:
        result = {"status": "failed", "note": str(exc)}

    result["state"] = changes(before, ctx.state)
    result["phase"] = phase
    return result


async def _create(graph: PipelineGraph, ctx: AgentContext) -> dict[str, Any]:
    for team in TEAMS:
        await graph.run_team(ctx, team, phase="create")
    return {"status": "awaiting_approval", "note": "ready for review on the Approval Desk"}


async def _fix(graph: PipelineGraph, ctx: AgentContext) -> dict[str, Any]:
    await graph.run_agents(ctx, [graph.agents["fixes_agent"]])
    plan = ctx.state.get("fix_plan") or {}
    fixable = {a.key for a in graph.agents.values() if a.team in FIXABLE_TEAMS}
    targets = set(plan.get("rerun", [])) & fixable
    rerun = graph.downstream(targets, FIXABLE_TEAMS)
    for team in FIXABLE_TEAMS:
        await graph.run_team(ctx, team, only=rerun)
    await graph.run_agents(ctx, [a for a in graph.team_agents("team_06_approval", "fix") if a.key != "fixes_agent"])
    names = ", ".join(sorted(targets)) or "nothing"
    return {"status": "awaiting_approval", "note": f"changes applied (re-ran {names} and what depends on it)"}


async def _publish(graph: PipelineGraph, ctx: AgentContext) -> dict[str, Any]:
    await graph.run_team(ctx, "team_06_approval", phase="publish")
    posted = ctx.state.get("post_ids") or {}
    errors = ctx.state.get("publish_errors") or {}
    result: dict[str, Any] = {"enqueue": ctx.control.get("enqueue", [])}
    resume_at = ctx.control.get("resume_at")
    if resume_at:
        when = datetime.fromtimestamp(resume_at, tz=timezone.utc).isoformat(timespec="minutes")
        result.update(status="scheduled", resume_at=resume_at, note=f"next post scheduled for {when} UTC")
    elif posted:
        note = f"posted to {', '.join(posted)}" + (f"; failed: {', '.join(errors)}" if errors else "")
        result.update(status="published", note=note)
    else:
        result.update(status="failed", note="nothing was posted: " + "; ".join(f"{k}: {v}" for k, v in errors.items()))
    return result


def now() -> float:
    return time.time()
