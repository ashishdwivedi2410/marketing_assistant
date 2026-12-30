"""Finds all 30 agents: every team_*/<name>_agent/ folder with a connect.py and agent.py."""

from __future__ import annotations

import importlib
import inspect
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.base_agent import BaseAgent  # noqa: E402

TEAMS = [
    "team_01_researcher",
    "team_02_competitor",
    "team_03_script_hook",
    "team_04_video_gen",
    "team_05_editor",
    "team_06_approval",
]


def agent_folders() -> list[tuple[str, Path]]:
    found = []
    for team in TEAMS:
        for folder in sorted((ROOT / team).iterdir()):
            if folder.is_dir() and (folder / "connect.py").exists():
                found.append((team, folder))
    return found


def load_connects() -> dict[str, dict[str, Any]]:
    connects = {}
    for team, folder in agent_folders():
        connect = importlib.import_module(f"{team}.{folder.name}.connect").CONNECT
        connects[connect["agent"]] = connect
    return dict(sorted(connects.items(), key=lambda kv: (TEAMS.index(kv[1]["team"]), kv[1]["order"])))


def load_agents() -> dict[str, BaseAgent]:
    """Every agent, created from its connect.py, in pipeline order."""
    agents = {}
    for team, folder in agent_folders():
        connect = importlib.import_module(f"{team}.{folder.name}.connect").CONNECT
        module = importlib.import_module(f"{team}.{folder.name}.agent")
        classes = [c for _, c in inspect.getmembers(module, inspect.isclass)
                   if issubclass(c, BaseAgent) and c is not BaseAgent and c.__module__ == module.__name__]
        if len(classes) != 1:
            raise RuntimeError(f"{folder}/agent.py must define exactly one agent class")
        agents[connect["agent"]] = classes[0](connect, folder)
    return dict(sorted(agents.items(), key=lambda kv: (TEAMS.index(kv[1].team), kv[1].connect["order"])))
