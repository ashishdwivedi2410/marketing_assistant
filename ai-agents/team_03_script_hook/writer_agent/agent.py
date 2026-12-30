"""Writer agent: writes the video script, title, caption and hashtags."""

from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent

WORDS_PER_SECOND = 2.5  # typical speaking pace for short-form voiceover


class WriterAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        state = ctx.state
        ranked = state.get("ranked_topics") or []
        if not ranked:
            raise AgentError("no topic to write about")
        choice = ranked[0]
        fmt = state.get("winning_formats") or {}
        seconds = fmt.get("length_seconds", 45)
        keywords = next((k for k in (state.get("keywords") or {}).get("topics", [])
                         if k.get("topic", "").lower() in choice["topic"].lower()), {})

        score = state.get("script_score") or {}
        data, _ = await self.ask_json(
            ctx,
            topic=choice["topic"],
            angle=choice.get("angle") or choice.get("reason", ""),
            viral_picks=state.get("viral_picks") or "none",
            format=fmt or "none",
            style_guide=state.get("style_guide") or "clear, friendly, direct",
            keywords=keywords or "none",
            seconds=seconds,
            target_words=int(seconds * WORDS_PER_SECOND),
            score_feedback=score.get("feedback") if score and not score.get("passed", True) else "none",
            fix=self.fix_instructions(ctx) or "none",
            reviewer_notes=state.get("reviewer_notes") if state.get("approval_status") == "changes_requested" else "none",
        )
        if not isinstance(data, dict) or not data.get("script"):
            raise AgentError("the model returned no script")
        hashtags = [h if h.startswith("#") else f"#{h}" for h in data.get("hashtags", []) if h][:15]
        return {
            "script_draft": {"topic": choice["topic"], "title": data.get("title", ""), "script": data["script"].strip()},
            "post_title": data.get("title", "")[:100],
            "post_caption": data.get("caption", "").strip(),
            "hashtags": hashtags,
            "_note": f"{len(data['script'].split())} words",
        }
