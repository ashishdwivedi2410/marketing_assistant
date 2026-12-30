"""B-Roll agent: footage for every scene that isn't the avatar.

For each scene it tries free stock footage first (Pexels). If nothing fits,
it generates a clip with the video model (Kling, falling back to Runway).
"""

import asyncio
from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent

MAX_PARALLEL = 3  # video generations at once


def clip_seconds(scene_seconds: float) -> int:
    """A length every video model accepts (Veo takes 4/6/8, Runway Gen-4.5 takes 2-10)."""
    if scene_seconds <= 4:
        return 4
    if scene_seconds <= 6:
        return 6
    return 8


class BRollAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        plan = ctx.state.get("scene_plan") or {}
        has_avatar = bool(ctx.state.get("avatar_clip"))
        scenes = [s for s in plan.get("scenes", []) if s["shot"] == "broll" or (s["shot"] == "avatar" and not has_avatar)]
        semaphore = asyncio.Semaphore(MAX_PARALLEL)

        async def one(scene: dict[str, Any]) -> tuple[str, dict[str, Any]]:
            async with semaphore:
                return scene["id"], await self.clip_for(ctx, scene)

        clips = dict(await asyncio.gather(*(one(s) for s in scenes)))
        stock = sum(1 for c in clips.values() if c["source"]["type"] == "stock")
        return {"broll_clips": clips, "_note": f"{len(clips)} clips ({stock} stock, {len(clips) - stock} generated)"}

    async def clip_for(self, ctx: AgentContext, scene: dict[str, Any]) -> dict[str, Any]:
        query = scene.get("broll_query") or scene["voiceover"][:60]
        seconds = scene["end"] - scene["start"]
        stock = ctx.tools.integration("media.stock_footage")
        if stock.is_configured():
            results = [r for r in await stock.search(query, orientation="portrait", per_page=5) if r.get("video_url")]
            if results:
                pick = next((r for r in results if (r.get("duration") or 0) >= seconds), results[0])
                data = await ctx.tools.download(pick["video_url"])
                asset = await ctx.tools.save_media(f"broll_{scene['id']}.mp4", data, "video/mp4")
                return {**asset, "source": {"type": "stock", "credit": pick.get("credit"), "page_url": pick.get("page_url")}}
        return await self.generate(ctx, scene, query, seconds)

    async def generate(self, ctx: AgentContext, scene: dict[str, Any], query: str, seconds: float) -> dict[str, Any]:
        style = (ctx.state.get("winning_formats") or {}).get("visual_style", "")
        prompt = self.prompt("Video prompt", shot=query, voiceover=scene["voiceover"], style=style,
                             fix=self.fix_instructions(ctx) or "none")
        job = await ctx.llm.start_video(self.key, self.model_choice(), prompt=prompt, aspect_ratio="9:16",
                                        duration_seconds=clip_seconds(seconds))
        interval = ctx.settings.get("poll_seconds", 10)
        for _ in range(ctx.settings.get("max_polls", 90)):
            if job["status"] in ("succeeded", "failed"):
                break
            await asyncio.sleep(interval)
            job = await ctx.llm.video_status(job["provider"], job["job_id"], job["model"])
        if job["status"] != "succeeded" or not job.get("video_url"):
            raise AgentError(f"scene {scene['id']}: video generation {job['status']}: {job.get('error') or 'timed out'}")
        data = await ctx.llm.download_video(job["provider"], job["video_url"])
        asset = await ctx.tools.save_media(f"broll_{scene['id']}.mp4", data, "video/mp4")
        return {**asset, "source": {"type": "generated", "provider": job["provider"], "model": job["model"]}}
