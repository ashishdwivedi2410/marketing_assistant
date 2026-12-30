"""Uploader agent: posts the approved video to each platform when its scheduled time comes.

Platforms whose time has come are posted now (through the backend's
integrations). For the rest it asks the backend to run the pipeline again at
the next scheduled time. Platforms already posted are never posted twice.
"""

import time
from typing import Any

from core.base_agent import AgentContext, BaseAgent

GRACE_SECONDS = 60  # post anything due within the next minute


class UploaderAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        state = ctx.state
        schedule = state.get("schedule") or {}
        already = dict(state.get("post_ids") or {})
        now = time.time()

        pending = [p for p in state.get("platforms") or [] if p not in already]
        due = [p for p in pending if (schedule.get(p) or {}).get("unix", 0) <= now + GRACE_SECONDS]
        later = [schedule[p]["unix"] for p in pending if p not in due]

        posted: dict[str, Any] = {}
        errors: dict[str, str] = {}
        if due:
            posted, errors = await ctx.tools.publish({**ctx.job, "state": state}, due)
            for result in posted.values():
                result["posted_at"] = now

        post_ids = {**already, **posted}
        all_errors = {**(state.get("publish_errors") or {}), **errors}
        updates: dict[str, Any] = {
            "post_ids": post_ids,
            "publish_errors": {p: e for p, e in all_errors.items() if p not in post_ids},
            "_new_posts": list(posted),
            "_note": (f"posted to {', '.join(posted) or 'nothing'}"
                      + (f"; failed: {', '.join(errors)}" if errors else "")
                      + (f"; {len(later)} scheduled" if later else "")),
        }
        if later:
            updates["_resume_at"] = min(later)
        return updates
