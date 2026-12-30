"""What every agent is built on.

An agent:
  - has a CONNECT dict (its connect.py): model, integrations, what it reads and writes
  - implements `run(ctx)`, which returns the state keys it writes
  - may use `ask_json()` to call its model with its prompt.md

Agents can also return control keys (starting with "_") that the orchestrator reads:
  _loop_back   True: run again from `loop_back_to` (the Scorer uses this)
  _resume_at   unix time to run the pipeline again (the Uploader, for scheduled posts)
  _enqueue     backend jobs to schedule (the Analytics agent, for metric pulls)
  _new_posts   platforms posted to in this run
  _note        one line shown in the agent log
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from core.llm_client import LLMClient, TextReply
from core.tools import Tools, extract_json, render


class AgentError(Exception):
    pass


@dataclass
class AgentContext:
    job: dict[str, Any]
    state: dict[str, Any]
    llm: LLMClient
    tools: Tools
    settings: dict[str, Any] = field(default_factory=dict)  # e.g. {"poll_seconds": 10}
    control: dict[str, Any] = field(default_factory=dict)  # filled from agents' "_" keys


class BaseAgent:
    def __init__(self, connect: dict[str, Any], folder: Path):
        self.connect = connect
        self.folder = folder
        self._prompt_sections: dict[str, str] | None = None

    # --- identity --------------------------------------------------------

    @property
    def key(self) -> str:
        return self.connect["agent"]

    @property
    def name(self) -> str:
        return self.connect["name"]

    @property
    def team(self) -> str:
        return self.connect["team"]

    @property
    def writes(self) -> list[str]:
        return self.connect["writes"]

    def __repr__(self) -> str:
        return f"<{self.key}>"

    # --- the work ----------------------------------------------------------

    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        raise NotImplementedError

    async def execute(self, ctx: AgentContext) -> dict[str, Any]:
        updates = await self.run(ctx) or {}
        unknown = {k for k in updates if not k.startswith("_")} - set(self.writes)
        if unknown:
            raise AgentError(f"{self.key} wrote keys not listed in its connect.py: {sorted(unknown)}")
        return updates

    # --- prompts and the model ---------------------------------------------

    def prompt_sections(self) -> dict[str, str]:
        """prompt.md split by '## Heading' into {"System": ..., "User": ...}."""
        if self._prompt_sections is None:
            path = self.folder / "prompt.md"
            text = path.read_text(encoding="utf-8") if path.exists() else ""
            parts = re.split(r"^## (.+)$", text, flags=re.MULTILINE)
            self._prompt_sections = {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}
        return self._prompt_sections

    def prompt(self, section: str, **values: Any) -> str:
        sections = self.prompt_sections()
        if section not in sections:
            raise AgentError(f"{self.key}/prompt.md has no '## {section}' section")
        return render(sections[section], values)

    def model_choice(self) -> dict[str, Any]:
        llm = self.connect["llm"]
        return {k: llm.get(k) for k in ("provider", "fallback", "model", "temperature")}

    async def ask(self, ctx: AgentContext, *, search: dict[str, Any] | None = None, **values: Any) -> TextReply:
        """search: live search options for models that can search (Grok). None = the model's default."""
        return await ctx.llm.text(
            self.key, self.model_choice(),
            system=self.prompt("System", **values), prompt=self.prompt("User", **values),
            max_tokens=self.connect["llm"].get("max_tokens", 2048), search=search,
        )

    async def ask_json(self, ctx: AgentContext, *, search: dict[str, Any] | None = None,
                       **values: Any) -> tuple[Any, TextReply]:
        """Calls the model and parses its JSON reply. Asks once more if the JSON is broken.

        With "cache_hours" in connect.py's llm block, a good answer is reused for the
        same prompt for that long (the backend's cache), so repeat research is free.
        """
        system, user = self.prompt("System", **values), self.prompt("User", **values)
        cache, ttl = ctx.tools.cache, self.connect["llm"].get("cache_hours", 0) * 3600
        key = None
        if cache is not None and ttl > 0:
            from app.services.cache import cache_key

            key = cache_key(f"agent:{self.key}", [self.model_choice(), system, user, search, ctx.job.get("workspace_id")])
            hit = await cache.get(key)
            if hit is not None:
                return hit["data"], TextReply(**hit["reply"])

        data, reply = await self._ask_json(ctx, system, user, search)
        if key is not None:
            await cache.set(key, {"data": data, "reply": asdict(reply)}, ttl)
        return data, reply

    async def _ask_json(self, ctx: AgentContext, system: str, user: str,
                        search: dict[str, Any] | None) -> tuple[Any, TextReply]:
        max_tokens = self.connect["llm"].get("max_tokens", 2048)
        reply = await ctx.llm.text(self.key, self.model_choice(), system=system, prompt=user, max_tokens=max_tokens,
                                   search=search)
        try:
            return extract_json(reply.text), reply
        except ValueError:
            messages = [
                {"role": "user", "content": user},
                {"role": "assistant", "content": reply.text},
                {"role": "user", "content": "That wasn't valid JSON. Reply again with only the JSON, nothing else."},
            ]
            # The retry only fixes the format, so it doesn't search again.
            reply = await ctx.llm.text(self.key, self.model_choice(), system=system, messages=messages, max_tokens=max_tokens,
                                       search={})
            try:
                return extract_json(reply.text), reply
            except ValueError as exc:
                raise AgentError(f"{self.key}: model did not return valid JSON") from exc

    # --- helpers -----------------------------------------------------------

    def fix_instructions(self, ctx: AgentContext) -> str | None:
        """What the reviewer asked this agent to change (set by the Fixes agent)."""
        plan = ctx.state.get("fix_plan") or {}
        return (plan.get("instructions") or {}).get(self.key)
