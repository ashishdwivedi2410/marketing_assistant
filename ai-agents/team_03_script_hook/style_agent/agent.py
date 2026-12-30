"""Style agent: the brand's voice rules, built from its profile and past posts."""

from typing import Any

from core.base_agent import AgentContext, BaseAgent


class StyleAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        profile = ctx.state.get("brand_profile") or {}
        if isinstance(profile.get("style_guide"), dict):  # the brand already wrote one
            return {"style_guide": profile["style_guide"], "_note": "using the brand's own style guide"}

        past = [p if isinstance(p, str) else p.get("text", "") for p in (ctx.state.get("past_posts") or [])][:20]
        data, _ = await self.ask_json(ctx, profile=profile or "not set", past_posts=past or "none yet")
        guide = data if isinstance(data, dict) else {}
        guide["basis"] = "past posts" if past else ("brand profile" if profile else "default")
        return {"style_guide": guide, "_note": f"style from {guide['basis']}"}
