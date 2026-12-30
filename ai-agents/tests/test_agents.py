"""Individual agents with a fake model and fake tools."""

import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fakes import FakeLLM

from core.tools import build_ass, extract_json, render
from team_04_video_gen.broll_agent.agent import clip_seconds
from team_04_video_gen.scenes_agent.agent import time_scenes
from team_05_editor.captions_agent.agent import caption_lines, estimate_words
from team_06_approval.schedule_agent.agent import best_hours


def iso(hours_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).isoformat().replace("+00:00", "Z")


# --- helpers ----------------------------------------------------------------------


def test_extract_json_handles_fences_and_chatter():
    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('Sure! Here it is: {"a": [1, 2]} Hope that helps.') == {"a": [1, 2]}
    with pytest.raises(ValueError):
        extract_json("no json here")


def test_render_fills_placeholders_and_keeps_json_braces():
    out = render('Topic: {{topic}}\nList: {{items}}\nReply {"a": 1} {{missing}}', {"topic": "abs", "items": ["x"]})
    assert "Topic: abs" in out and '"x"' in out and 'Reply {"a": 1} (none)' in out


# --- researcher -----------------------------------------------------------------


async def test_trends_sorts_topics_and_keeps_sources(agents, make_ctx):
    llm = FakeLLM({"trends_agent": {"topics": [
        {"topic": "low", "trend_score": 3}, {"topic": "high", "trend_score": "9", "sources": ["https://a.com"]}]}},
        citations=["https://src.com"])
    updates = await agents["trends_agent"].execute(make_ctx({"niche": "fitness"}, llm=llm))
    topics = updates["trend_candidates"]["topics"]
    assert [t["topic"] for t in topics] == ["high", "low"] and topics[0]["trend_score"] == 9.0
    assert updates["trend_candidates"]["sources"] == ["https://src.com"]


async def test_ranker_keeps_the_users_topic_first(agents, make_ctx):
    llm = FakeLLM({"ranker_agent": {"ranked": [{"topic": "something else", "score": 9}, {"topic": "Desk stretches", "score": 6}]}})
    updates = await agents["ranker_agent"].execute(make_ctx({"topic": "desk stretches", "niche": "fitness"}, llm=llm))
    assert updates["ranked_topics"][0]["topic"] == "Desk stretches"


async def test_reddit_skips_without_keys(agents, make_ctx):
    reddit = SimpleNamespace(is_configured=lambda: False)
    updates = await agents["reddit_agent"].execute(make_ctx({"niche": "x"}, integrations={"sources.reddit": reddit}))
    assert "skipped" in updates["reddit_insights"]


# --- competitor -------------------------------------------------------------------


async def test_watch_and_views_find_fast_and_outlier_posts(agents, make_ctx):
    posts = [
        {"id": "a", "account": "c1", "views": 100, "published_at": iso(100)},
        {"id": "b", "account": "c1", "views": 120, "published_at": iso(90)},
        {"id": "c", "account": "c1", "views": 900, "published_at": iso(80)},  # 7.5x the median
        {"id": "d", "account": "c1", "views": 500, "published_at": iso(2)},   # 250 views/hour
    ]
    ctx = make_ctx({"competitor_posts": {"posts": posts}})
    ctx.state.update(await agents["watch_24h_agent"].execute(ctx))
    assert [v["id"] for v in ctx.state["competitor_velocity"]] == ["d"]
    assert ctx.state["competitor_velocity"][0]["views_per_hour"] == pytest.approx(250, rel=0.01)

    outliers = (await agents["views_agent"].execute(ctx))["competitor_outliers"]
    assert {o["id"] for o in outliers} == {"c", "d"}


async def test_viral_pick_only_keeps_real_posts(agents, make_ctx):
    llm = FakeLLM({"viral_pick_agent": {"picks": [{"id": "c", "why_it_worked": "w"}, {"id": "made-up", "why_it_worked": "x"}]}})
    ctx = make_ctx({"competitor_outliers": [{"id": "c", "title": "Real", "url": "u", "views": 9}], "ranked_topics": []}, llm=llm)
    picks = (await agents["viral_pick_agent"].execute(ctx))["viral_picks"]
    assert [p["id"] for p in picks] == ["c"] and picks[0]["title"] == "Real"


async def test_format_clamps_length(agents, make_ctx):
    llm = FakeLLM({"format_agent": {"length_seconds": 600, "hook_type": "question"}})
    fmt = (await agents["format_agent"].execute(make_ctx({}, llm=llm)))["winning_formats"]
    assert fmt["length_seconds"] == 90 and fmt["basis"] == "assumed"


# --- script -------------------------------------------------------------------------


async def test_writer_includes_reviewer_fix(agents, make_ctx):
    llm = FakeLLM({"writer_agent": {"title": "T", "script": "Words here.", "caption": "C", "hashtags": ["fit", "#gym"]}})
    state = {"ranked_topics": [{"topic": "abs"}], "fix_plan": {"instructions": {"writer_agent": "make it funnier"}}}
    updates = await agents["writer_agent"].execute(make_ctx(state, llm=llm))
    assert updates["hashtags"] == ["#fit", "#gym"] and updates["post_title"] == "T"
    assert "make it funnier" in llm.calls[0]["prompt"]


async def test_scorer_flags_a_loop_below_7(agents, make_ctx):
    llm = FakeLLM({"scorer_agent": {"score": 6.5, "feedback": ["x"], "best_hook_index": 5}})
    state = {"script_draft": {"script": "s"}, "hook_options": [{"hook": "a"}, {"hook": "b"}]}
    updates = await agents["scorer_agent"].execute(make_ctx(state, llm=llm))
    assert updates["_loop_back"] is True and updates["chosen_hook"] == "a"  # bad index falls back to the first


# --- video ----------------------------------------------------------------------------


def test_scenes_get_ids_valid_shots_and_times():
    scenes, total = time_scenes([{"voiceover": "one two three four five", "shot": "avatar"},
                                 {"voiceover": "six", "shot": "drone"}, {"voiceover": ""}])
    assert [s["id"] for s in scenes] == ["s1", "s2"] and scenes[1]["shot"] == "broll"
    assert scenes[0]["end"] == 2.0 and scenes[1]["start"] == 2.0 and total == 3.5  # min 1.5s per scene


def test_clip_lengths_fit_every_video_model():
    assert [clip_seconds(s) for s in (1, 4.5, 6, 9)] == [4, 6, 6, 8]


async def test_broll_prefers_stock_then_generates(agents, make_ctx, tmp_path):
    calls = []

    async def search(query, orientation, per_page):
        calls.append(query)
        return [{"video_url": "https://stock.test/1.mp4", "duration": 10, "credit": "Ann"}] if "dog" in query else []

    stock = SimpleNamespace(is_configured=lambda: True, search=search)
    plan = {"scenes": [
        {"id": "s1", "shot": "broll", "broll_query": "dog running", "voiceover": "a", "start": 0, "end": 2},
        {"id": "s2", "shot": "broll", "broll_query": "rare thing", "voiceover": "b", "start": 2, "end": 7},
        {"id": "s3", "shot": "text", "voiceover": "c", "start": 7, "end": 8},
    ]}
    llm = FakeLLM()
    ctx = make_ctx({"scene_plan": plan, "avatar_clip": None}, llm=llm, integrations={"media.stock_footage": stock})
    clips = (await agents["broll_agent"].execute(ctx))["broll_clips"]

    assert set(clips) == {"s1", "s2"}  # text scenes need no footage
    assert clips["s1"]["source"]["type"] == "stock" and clips["s2"]["source"]["type"] == "generated"
    assert [c for c in llm.calls if c["agent"] == "broll_agent"][0]["duration"] == 6


def test_captions_estimate_and_group_words():
    words = estimate_words("one two three four five six seven", 7.0)
    assert words[0]["start"] == 0 and words[-1]["end"] == pytest.approx(7.0)
    lines = caption_lines(words)
    assert [line[2] for line in lines] == ["ONE TWO THREE", "FOUR FIVE SIX", "SEVEN"]
    ass = build_ass(lines)
    assert "PlayResY: 1920" in ass and ass.count("Dialogue:") == 3


# --- approval ---------------------------------------------------------------------------


async def test_schedule_defaults_and_post_immediately(agents, make_ctx):
    updates = await agents["schedule_agent"].execute(make_ctx({"platforms": ["youtube", "tiktok"], "timezone": "Asia/Kolkata"}))
    yt = datetime.fromisoformat(updates["schedule"]["youtube"]["at"])
    assert yt.hour == 18 and yt > datetime.now(ZoneInfo("Asia/Kolkata")) and updates["schedule"]["youtube"]["basis"] == "starting default"

    now = (await agents["schedule_agent"].execute(make_ctx({"platforms": ["youtube"], "brand_profile": {"post_immediately": True}})))
    assert now["schedule"]["youtube"]["unix"] <= time.time() + 1


def test_schedule_learns_the_best_hour():
    tz = ZoneInfo("UTC")
    day = datetime(2026, 12, 1, tzinfo=tz)
    rows = [{"platform": "youtube", "posted_at": (day + timedelta(days=i, hours=h)).timestamp(), "metrics": {"views": v}}
            for i, (h, v) in enumerate([(9, 100), (9, 120), (21, 900), (21, 700)])]
    assert best_hours(rows, tz) == {"youtube": 21}
    assert best_hours(rows[:2], tz) == {}  # fewer than 3 posts: not enough to learn from


async def test_uploader_posts_due_platforms_and_schedules_the_rest(agents, make_ctx):
    now = time.time()
    ctx = make_ctx({"platforms": ["youtube", "tiktok"], "final_video": {"storage_key": "k"},
                    "schedule": {"youtube": {"unix": now - 10}, "tiktok": {"unix": now + 3600}}})
    ctx.tools.publish_result = ({"youtube": {"platform": "youtube", "post_id": "v1"}}, {})

    updates = await agents["uploader_agent"].execute(ctx)

    assert ctx.tools.published == [["youtube"]]
    assert updates["post_ids"]["youtube"]["post_id"] == "v1" and updates["_resume_at"] == now + 3600
    ctx.state.update({k: v for k, v in updates.items() if not k.startswith("_")})
    ctx.state["schedule"]["tiktok"]["unix"] = now - 1
    ctx.tools.publish_result = ({"tiktok": {"platform": "tiktok", "post_id": "t1"}}, {})
    again = await agents["uploader_agent"].execute(ctx)
    assert ctx.tools.published[-1] == ["tiktok"] and set(again["post_ids"]) == {"youtube", "tiktok"}  # never twice


async def test_fixes_keeps_only_known_agents(agents, make_ctx):
    llm = FakeLLM({"fixes_agent": {"rerun": ["cover_agent", "hacker_agent"], "instructions": {"cover_agent": "brighter"}}})
    plan = (await agents["fixes_agent"].execute(make_ctx({"reviewer_notes": "cover too dark"}, llm=llm)))["fix_plan"]
    assert plan["rerun"] == ["cover_agent"] and plan["instructions"] == {"cover_agent": "brighter"}

    llm = FakeLLM({"fixes_agent": {"rerun": []}})
    plan = (await agents["fixes_agent"].execute(make_ctx({"reviewer_notes": "meh"}, llm=llm)))["fix_plan"]
    assert plan["rerun"] == ["writer_agent"] and plan["instructions"]["writer_agent"] == "meh"


async def test_desk_builds_the_review_package(agents, make_ctx):
    state = {"final_video": {"storage_key": "v"}, "post_title": "T", "platforms": ["youtube"],
             "fact_check_report": {"claims": [{"claim": "x", "verdict": "softened"}, {"claim": "y", "verdict": "supported"}]}}
    updates = await agents["desk_agent"].execute(make_ctx(state))
    assert updates["approval_status"] == "pending"
    assert [f["claim"] for f in updates["review_package"]["fact_check_flags"]] == ["x"]


async def test_analytics_schedules_three_metric_pulls(agents, make_ctx):
    ctx = make_ctx({"post_ids": {"youtube": {"post_id": "v1"}}})
    ctx.control["new_posts"] = ["youtube"]
    updates = await agents["analytics_agent"].execute(ctx)
    assert [e["name"] for e in updates["_enqueue"]] == ["pull_post_metrics"] * 3
    assert set(updates["performance"]["metric_pulls"]) == {"1h", "24h", "7d"}
