"""Desk agent: puts the finished post on the Approval Desk. The pipeline stops here until a person decides."""

from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent


class DeskAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        state = ctx.state
        video = state.get("final_video")
        if not video:
            raise AgentError("no finished video to review")
        claims = (state.get("fact_check_report") or {}).get("claims", [])
        covers = state.get("cover_options") or []
        package = {
            "video": video,
            "cover": covers[0] if covers else None,
            "title": state.get("post_title", ""),
            "caption": state.get("post_caption", ""),
            "hashtags": state.get("hashtags") or [],
            "platforms": state.get("platforms") or [],
            "schedule": state.get("schedule") or {},
            "fact_check_flags": [c for c in claims if c.get("verdict") != "supported"],
        }
        return {"approval_status": "pending", "review_package": package, "_note": "waiting for a person to approve"}
