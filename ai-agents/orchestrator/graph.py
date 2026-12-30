"""Runs agents in the right order, built from each agent's connect.py.

  - Teams run one after another.
  - Inside a team, agents run in "waves": an agent starts once everything in
    its `depends_on` has finished; agents in the same wave run at the same time.
  - An agent with `loop_back_to` can send the work back (Scorer -> Writer), at most MAX_LOOPS times.
  - If a non-critical agent fails, its outputs are set to None and the pipeline goes on.
    If a critical one fails, the run stops with AgentFailed.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from core.base_agent import AgentContext, BaseAgent
from core.registry import TEAMS

MAX_LOOPS = 2
LOG_LIMIT = 300


class AgentFailed(Exception):
    def __init__(self, agent: str, error: Exception):
        super().__init__(f"{agent} failed: {error}")
        self.agent = agent
        self.error = error


class PipelineGraph:
    def __init__(self, agents: dict[str, BaseAgent]):
        self.agents = agents

    # --- shape ---------------------------------------------------------------

    def team_agents(self, team: str, phase: str | None = None) -> list[BaseAgent]:
        return [a for a in self.agents.values()
                if a.team == team and (phase is None or phase in a.connect["runs_in"])]

    def waves(self, agents: list[BaseAgent]) -> list[list[BaseAgent]]:
        """Groups agents so each one comes after its depends_on (those outside the group count as done)."""
        keys = {a.key for a in agents}
        done: set[str] = set()
        remaining = list(agents)
        waves = []
        while remaining:
            ready = [a for a in remaining if all(d in done or d not in keys for d in a.connect["depends_on"])]
            if not ready:
                raise RuntimeError(f"depends_on cycle among {[a.key for a in remaining]}")
            waves.append(ready)
            done |= {a.key for a in ready}
            remaining = [a for a in remaining if a not in ready]
        return waves

    def downstream(self, keys: set[str], teams: list[str]) -> set[str]:
        """Every agent in `teams` that (directly or not) uses what `keys` write."""
        candidates = [a for a in self.agents.values() if a.team in teams]
        affected = set(keys)
        changed = {w for k in keys for w in self.agents[k].writes}
        grew = True
        while grew:  # repeat until stable: order inside a team isn't always data order
            grew = False
            for agent in candidates:
                if agent.key in affected:
                    continue
                reads = set(agent.connect["reads"]) | set(agent.connect.get("optional_reads", []))
                if reads & changed:
                    affected.add(agent.key)
                    changed |= set(agent.writes)
                    grew = True
        return affected

    # --- running -----------------------------------------------------------------

    async def run_team(self, ctx: AgentContext, team: str, *, phase: str = "create", only: set[str] | None = None) -> None:
        agents = [a for a in self.team_agents(team, phase if only is None else None) if only is None or a.key in only]
        await self.run_agents(ctx, agents)

    async def run_agents(self, ctx: AgentContext, agents: list[BaseAgent]) -> None:
        loops: dict[str, int] = ctx.control.setdefault("loops", {})
        for wave in self.waves(agents):
            results = await asyncio.gather(*(self.run_one(ctx, agent) for agent in wave))
            for agent, updates in zip(wave, results, strict=True):
                target = agent.connect.get("loop_back_to")
                if updates.get("_loop_back") and target and loops.get(agent.key, 0) < MAX_LOOPS:
                    loops[agent.key] = loops.get(agent.key, 0) + 1
                    lo, hi = self.agents[target].connect["order"], agent.connect["order"]
                    segment = [a for a in self.team_agents(agent.team) if lo <= a.connect["order"] <= hi]
                    await self.run_agents(ctx, segment)

    async def run_one(self, ctx: AgentContext, agent: BaseAgent) -> dict[str, Any]:
        started = time.time()
        entry: dict[str, Any] = {"agent": agent.key, "at": started}
        try:
            updates = await agent.execute(ctx)
            entry["ok"] = True
        except Exception as exc:  # noqa: BLE001 - recorded below; critical agents stop the run
            entry.update(ok=False, error=str(exc)[:500])
            self._log(ctx, entry, started)
            if agent.connect.get("critical", True):
                raise AgentFailed(agent.key, exc) from exc
            updates = {key: None for key in agent.writes}

        for key, value in updates.items():
            if not key.startswith("_"):
                ctx.state[key] = value
        if updates.get("_resume_at"):
            current = ctx.control.get("resume_at")
            ctx.control["resume_at"] = min(current, updates["_resume_at"]) if current else updates["_resume_at"]
        ctx.control.setdefault("enqueue", []).extend(updates.get("_enqueue", []))
        ctx.control.setdefault("new_posts", []).extend(updates.get("_new_posts", []))
        if updates.get("_note"):
            entry["note"] = updates["_note"]
        if entry["ok"]:
            self._log(ctx, entry, started)
        return updates

    @staticmethod
    def _log(ctx: AgentContext, entry: dict[str, Any], started: float) -> None:
        entry["seconds"] = round(time.time() - started, 2)
        log = list(ctx.state.get("agent_log") or [])
        log.append(entry)
        ctx.state["agent_log"] = log[-LOG_LIMIT:]


def teams_between(first: str, last: str) -> list[str]:
    return TEAMS[TEAMS.index(first): TEAMS.index(last) + 1]
