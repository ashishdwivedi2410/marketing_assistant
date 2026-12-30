"""The graph runs agents in order, loops the Scorer back, and survives non-critical failures."""

import pytest
from fakes import FakeLLM

from core.registry import TEAMS
from orchestrator.graph import AgentFailed, PipelineGraph

WRITER = {"title": "T", "script": "Do this. Then that. Follow for more.", "caption": "c", "hashtags": ["x"]}
HOOKS = {"hooks": [{"hook": "Hook A", "type": "question"}, {"hook": "Hook B", "type": "claim"}, {"hook": "Hook C", "type": "fact"}]}


def test_waves_follow_depends_on(agents):
    graph = PipelineGraph(agents)
    waves = [[a.key for a in w] for w in graph.waves(graph.team_agents("team_04_video_gen", "create"))]
    assert waves == [["voice_agent", "scenes_agent"], ["ai_avatar_agent"], ["broll_agent", "lip_sync_agent"]]


def test_team_06_runs_different_agents_per_phase(agents):
    graph = PipelineGraph(agents)
    assert [a.key for a in graph.team_agents("team_06_approval", "create")] == ["desk_agent", "schedule_agent"]
    assert {a.key for a in graph.team_agents("team_06_approval", "fix")} == {"desk_agent", "fixes_agent", "schedule_agent"}
    assert [a.key for a in graph.team_agents("team_06_approval", "publish")] == ["uploader_agent", "analytics_agent"]


def test_downstream_of_a_fix(agents):
    graph = PipelineGraph(agents)
    fixable = TEAMS[2:5]
    assert graph.downstream({"cover_agent"}, fixable) == {"cover_agent"}
    assert graph.downstream({"captions_agent"}, fixable) == {"captions_agent", "motion_agent", "sound_agent"}
    writer = graph.downstream({"writer_agent"}, fixable)
    assert {"hooks_agent", "scorer_agent", "fact_check_agent", "scenes_agent", "voice_agent", "ai_avatar_agent",
            "broll_agent", "cuts_agent", "captions_agent", "sound_agent", "cover_agent"} <= writer
    assert "style_agent" not in writer


async def test_scorer_sends_weak_scripts_back_to_writer(agents, make_ctx):
    llm = FakeLLM({
        "style_agent": {"voice": ["upbeat"]},
        "writer_agent": WRITER,
        "hooks_agent": HOOKS,
        "scorer_agent": [{"score": 5, "feedback": ["weak payoff"], "best_hook_index": 0},
                         {"score": 8, "feedback": [], "best_hook_index": 2}],
        "fact_check_agent": {"claims": [], "revised_script": WRITER["script"]},
    })
    ctx = make_ctx({"ranked_topics": [{"topic": "abs"}]}, llm=llm)

    await PipelineGraph(agents).run_team(ctx, "team_03_script_hook")

    called = [c["agent"] for c in llm.calls]
    assert called.count("writer_agent") == 2 and called.count("scorer_agent") == 2
    assert "weak payoff" in [c for c in llm.calls if c["agent"] == "writer_agent"][1]["prompt"]
    assert ctx.state["chosen_hook"] == "Hook C" and ctx.state["script_final"]["full_text"].startswith("Hook C")


async def test_loop_stops_after_two_retries(agents, make_ctx):
    llm = FakeLLM({
        "style_agent": {"voice": []}, "writer_agent": WRITER, "hooks_agent": HOOKS,
        "scorer_agent": {"score": 3, "feedback": ["bad"], "best_hook_index": 0},
        "fact_check_agent": {"claims": [], "revised_script": "x"},
    })
    ctx = make_ctx({"ranked_topics": [{"topic": "abs"}]}, llm=llm)

    await PipelineGraph(agents).run_team(ctx, "team_03_script_hook")

    assert [c["agent"] for c in llm.calls].count("writer_agent") == 3  # first try + 2 retries
    assert ctx.state["script_score"]["passed"] is False and ctx.state["script_final"]


async def test_non_critical_failure_continues_critical_failure_stops(agents, make_ctx):
    graph = PipelineGraph(agents)
    ctx = make_ctx({"niche": "fitness"}, llm=FakeLLM({}))  # trends has no reply -> KeyError
    await graph.run_agents(ctx, [agents["trends_agent"]])
    assert ctx.state["trend_candidates"] is None
    assert ctx.state["agent_log"][-1]["ok"] is False

    with pytest.raises(AgentFailed, match="writer_agent"):
        await graph.run_agents(make_ctx({}), [agents["writer_agent"]])
