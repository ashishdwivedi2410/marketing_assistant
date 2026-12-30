"""Hooks agent: writes alternative opening lines for the first 2-3 seconds."""

from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent

MIN_HOOKS = 3


class HooksAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        script = ctx.state.get("script_draft") or {}
        data, _ = await self.ask_json(
            ctx,
            script=script.get("script", ""),
            title=script.get("title", ""),
            style_guide=ctx.state.get("style_guide") or "clear, friendly, direct",
            hook_type=(ctx.state.get("winning_formats") or {}).get("hook_type", "any"),
            fix=self.fix_instructions(ctx) or "none",
        )
        hooks = [h for h in (data.get("hooks", []) if isinstance(data, dict) else [])
                 if isinstance(h, dict) and h.get("hook")]
        if len(hooks) < MIN_HOOKS:
            raise AgentError(f"only {len(hooks)} hooks returned, need at least {MIN_HOOKS}")
        return {"hook_options": hooks[:8], "_note": f"{len(hooks)} hooks"}
