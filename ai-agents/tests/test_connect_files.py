"""Every agent folder is complete and every connect.py fits together with the others and the backend."""

from core.registry import ROOT, TEAMS, load_connects
from orchestrator.state import BACKEND_KEYS, INPUTS

REQUIRED_FIELDS = {"agent", "name", "team", "order", "llm", "integrations", "tools", "reads", "optional_reads",
                   "writes", "depends_on", "runs_in", "critical", "loop_back_to", "human_in_loop"}


def test_30_agents_5_per_team():
    connects = load_connects()
    assert len(connects) == 30
    for team in TEAMS:
        team_agents = [c for c in connects.values() if c["team"] == team]
        assert len(team_agents) == 5, team
        assert sorted(c["order"] for c in team_agents) == [1, 2, 3, 4, 5], team


def test_every_agent_folder_has_its_files():
    for connect in load_connects().values():
        folder = ROOT / connect["team"] / connect["agent"]
        assert set(connect) == REQUIRED_FIELDS, connect["agent"]
        for name in ("README.md", "connect.py", "agent.py", "__init__.py"):
            assert (folder / name).exists(), f"{folder.name}/{name}"
        assert (folder / "prompt.md").exists() == connect["llm"]["uses_llm"], f"{folder.name}: prompt.md iff it uses a model"


def test_every_folder_has_a_readme():
    for folder in [ROOT, *[p for p in ROOT.rglob("*") if p.is_dir()]]:
        if any(part.startswith((".", "__")) for part in folder.relative_to(ROOT).parts):
            continue  # caches and hidden folders
        assert (folder / "README.md").exists(), f"missing README in {folder.relative_to(ROOT)}"


def test_every_read_is_written_earlier():
    """An agent may only read inputs, backend keys, or what earlier agents wrote."""
    connects = load_connects()
    available = set(INPUTS) | set(BACKEND_KEYS)
    create_writes = {w for c in connects.values() if "create" in c["runs_in"] for w in c["writes"]}

    def ancestors(key, seen=None):
        seen = seen or set()
        for dep in connects[key]["depends_on"]:
            if dep not in seen:
                seen.add(dep)
                ancestors(dep, seen)
        return seen

    for key, connect in connects.items():
        team_index = TEAMS.index(connect["team"])
        allowed = set(available)
        allowed |= {w for c in connects.values() if TEAMS.index(c["team"]) < team_index for w in c["writes"]}
        allowed |= {w for a in ancestors(key) for w in connects[a]["writes"]}
        if "publish" in connect["runs_in"] or "fix" in connect["runs_in"]:
            allowed |= create_writes
        missing = set(connect["reads"]) - allowed
        assert not missing, f"{key} reads {missing} before anything writes it"


def test_each_state_key_has_one_writer():
    writers: dict[str, str] = {}
    for key, connect in load_connects().items():
        for written in connect["writes"]:
            assert written not in writers, f"{written} written by {writers.get(written)} and {key}"
            writers[written] = key


def test_depends_on_stays_inside_the_team():
    connects = load_connects()
    for key, connect in connects.items():
        for dep in connect["depends_on"]:
            assert connects[dep]["team"] == connect["team"], f"{key} depends on {dep} in another team"
        if connect["loop_back_to"]:
            assert connects[connect["loop_back_to"]]["team"] == connect["team"]


def test_models_and_integrations_exist_in_the_backend():
    from app.core.config import Settings
    from app.integrations.registry import INTEGRATIONS
    from app.llm.registry import ProviderRegistry

    providers = ProviderRegistry(Settings(_env_file=None))
    for key, connect in load_connects().items():
        llm = connect["llm"]
        if llm["uses_llm"]:
            names = providers.names(llm["kind"])
            # No fallback is allowed when only one provider can do the job (24h Watch needs Grok's X search).
            assert llm["provider"] in names and (llm["fallback"] is None or llm["fallback"] in names), key
        for name in connect["integrations"]:
            assert name == "social.*" or name in INTEGRATIONS, f"{key}: unknown integration {name}"


def test_backend_agent_catalog_matches_connect_files():
    """The backend's copy of the 30 agents (shown before ai-agents runs) must agree with connect.py."""
    from app.services.agent_catalog import AGENTS

    connects = load_connects()
    assert set(AGENTS) == set(connects)
    for key, connect in connects.items():
        catalog = AGENTS[key]
        assert catalog["team"] == connect["team"] and catalog["name"] == connect["name"], key
        assert catalog["kind"] == connect["llm"]["kind"], key
        if connect["llm"]["uses_llm"]:
            assert catalog["default"] == {"provider": connect["llm"]["provider"], "fallback": connect["llm"]["fallback"]}, key
