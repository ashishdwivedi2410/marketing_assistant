"""Format agent: works out the video format that's winning (length, hook type, structure, look)."""

from typing import Any

from core.base_agent import AgentContext, BaseAgent

MIN_SECONDS, MAX_SECONDS, DEFAULT_SECONDS = 15, 90, 45


class FormatAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        picks = ctx.state.get("viral_picks") or []
        youtube = ctx.state.get("youtube_insights") or {}
        basis = "competitors" if picks else ("youtube" if youtube.get("patterns") else "assumed")
        data, _ = await self.ask_json(
            ctx,
            picks=picks or "none",
            patterns={k: youtube.get(k) for k in ("patterns", "typical_length", "title_formulas")} if youtube else "none",
        )
        fmt = data if isinstance(data, dict) else {}
        try:
            seconds = int(fmt.get("length_seconds", DEFAULT_SECONDS))
        except (TypeError, ValueError):
            seconds = DEFAULT_SECONDS
        fmt["length_seconds"] = max(MIN_SECONDS, min(MAX_SECONDS, seconds))
        fmt["basis"] = basis
        return {"winning_formats": fmt, "_note": f"{fmt['length_seconds']}s, {fmt.get('hook_type', 'any')} hook ({basis})"}
