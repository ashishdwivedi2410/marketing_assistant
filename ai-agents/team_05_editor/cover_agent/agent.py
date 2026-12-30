"""Cover agent: thumbnail / cover images for the post (GPT Image, falling back to Gemini Image)."""

from typing import Any

from core.base_agent import AgentContext, BaseAgent
from core.tools import extension_for

MAX_COVERS = 3


class CoverAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        final = ctx.state.get("script_final") or {}
        style = ctx.state.get("style_guide") or {}
        title = ctx.state.get("post_title") or final.get("title", "")
        prompt = self.prompt(
            "Image prompt",
            title=title,
            hook=ctx.state.get("chosen_hook") or final.get("hook", ""),
            voice=", ".join(style.get("voice", [])) if isinstance(style, dict) else "",
            fix=self.fix_instructions(ctx) or "none",
        )
        reply = await ctx.llm.image(self.key, self.model_choice(), prompt=prompt, size="1024x1536")
        ext = extension_for(reply.mime_type) or ".png"
        covers = []
        for i, image in enumerate(reply.images[:MAX_COVERS]):
            asset = await ctx.tools.save_media(f"cover_{i + 1}{ext}", image, reply.mime_type)
            covers.append({**asset, "title_text": title, "model": f"{reply.provider}/{reply.model}"})
        return {"cover_options": covers, "_note": f"{len(covers)} cover(s) from {reply.provider}"}
