"""The pipeline state: one dict per job that agents read from and write to.

It lives in the backend job (job["state"]), so it survives between runs:
the create run, any fix runs after "request changes", and the publish run.
"""

from __future__ import annotations

from typing import Any

# Given when the job is created (POST /api/pipeline/jobs "inputs"), or filled in here.
INPUTS: dict[str, str] = {
    "topic": "The topic the user picked, if any (else the Researcher picks one)",
    "platforms": "Where to post: youtube, instagram, tiktok, facebook...",
    "niche": "The workspace's subject and audience",
    "region": "Two-letter country code to focus research on, e.g. IN",
    "timezone": "IANA time zone for posting times, e.g. Asia/Kolkata",
    "brand_profile": ("Brand name, tone, do/don't list, voice_id, music_url, post_immediately, "
                      "avatar_id (HeyGen presenter), presenter_video_url (your own talking footage)"),
    "competitor_accounts": "Competitor accounts per platform, e.g. {'youtube': ['UC...'], 'x': ['handle']}",
    "past_posts": "The brand's previous post texts, for the Style agent",
    "subreddits": "Subreddits to research (default: all of Reddit)",
    "site_url": "The brand's website in Search Console, for the Keywords agent",
    "music_url": "Background music file URL for the Sound agent",
    "performance_history": "Metrics of past posts (loaded from the backend on every run)",
}

# Written by the backend's Approval Desk routes, not by agents.
BACKEND_KEYS: dict[str, str] = {
    "approval_status": "pending, approved, rejected, or changes_requested",
    "reviewer_notes": "What the reviewer wants changed",
}

# Not saved back to the job (reloaded every run).
EPHEMERAL = {"performance_history"}


def initial_state(job: dict[str, Any], performance_history: list[dict[str, Any]]) -> dict[str, Any]:
    state = dict(job.get("state") or {})
    state.setdefault("topic", job.get("topic"))
    state.setdefault("platforms", list(job.get("platforms") or []))
    state.setdefault("niche", job.get("topic") or "general audience")
    state.setdefault("region", None)
    state.setdefault("timezone", "UTC")
    state.setdefault("brand_profile", {})
    state.setdefault("competitor_accounts", {})
    state.setdefault("past_posts", [])
    state.setdefault("subreddits", [])
    state["performance_history"] = performance_history
    return state


def changes(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """The keys this run added or changed, to save back to the job."""
    return {k: v for k, v in after.items() if k not in EPHEMERAL and before.get(k, object()) != v}
