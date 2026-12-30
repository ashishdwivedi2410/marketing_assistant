"""Builds the server's .env from GitHub Secrets and Variables. GitHub Actions runs this.

  python3 devops/scripts/write_env.py --out server.env \
      --names backend/.env.example --defaults devops/env/production.env.example \
      --set IMAGE_OWNER=me --set IMAGE_TAG=<commit>

Secrets and variables come in as JSON in the SECRETS_JSON and VARS_JSON environment
variables (the workflow passes toJSON(secrets) and toJSON(vars)).

  - Only names listed in the --names / --defaults files are written, so deploy-only
    secrets (EC2_SSH_KEY and the like) never reach the server.
  - A secret wins over a variable with the same name; a --defaults file's value comes last.
  - Empty values are left out, so the backend's own defaults apply.
  - Names marked "# required" in a --defaults file must have a value, or this stops.
  - Values are written in single quotes, so Docker Compose never treats a "$" in a key as a variable.
The file is created readable by its owner only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

NAME = re.compile(r"^([A-Z][A-Z0-9_]*)=(.*)$")
URL_SAFE = re.compile(r"^[A-Za-z0-9_-]+$")


def parse_example(path: Path) -> list[tuple[str, str, bool]]:
    """(name, default, required) for each NAME=value line. A " # " starts a comment."""
    rows = []
    for line in path.read_text().splitlines():
        match = NAME.match(line.strip())
        if not match:
            continue
        name, rest = match.groups()
        value, _, comment = rest.partition(" #")
        rows.append((name, value.strip(), comment.strip().startswith("required")))
    return rows


def build(names_files: list[Path], defaults_files: list[Path], secrets: dict, variables: dict,
          fixed: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    order: list[str] = []
    defaults: dict[str, str] = {}
    required: set[str] = set()
    for path in names_files:
        for name, _, _ in parse_example(path):  # backend defaults are for local runs, so only the names count
            order.append(name)
    for path in defaults_files:
        for name, value, is_required in parse_example(path):
            order.append(name)
            defaults[name] = value
            if is_required:
                required.add(name)

    values: dict[str, str] = {}
    for name in dict.fromkeys(order):
        value = secrets.get(name) or variables.get(name) or defaults.get(name) or ""
        if str(value).strip():
            values[name] = str(value).strip()
    values.update(fixed)

    problems = [f"{name} is required: add it as a GitHub Secret or Variable" for name in sorted(required) if name not in values]
    for name, value in values.items():
        if "'" in value or "\n" in value:
            problems.append(f"{name} contains a quote or a line break, which .env files can't hold")
    if "POSTGRES_PASSWORD" in values and not URL_SAFE.match(values["POSTGRES_PASSWORD"]):
        problems.append("POSTGRES_PASSWORD may only use letters, digits, - and _ (it goes into a database URL)")
    if "JWT_SECRET" in values and len(values["JWT_SECRET"]) < 32:
        problems.append("JWT_SECRET must be at least 32 characters")
    if "TOKEN_ENCRYPTION_KEY" in values and len(values["TOKEN_ENCRYPTION_KEY"]) != 44:
        problems.append("TOKEN_ENCRYPTION_KEY doesn't look like a Fernet key (44 characters)")
    return values, problems


def render(values: dict[str, str]) -> str:
    lines = ["# Written by GitHub Actions from your GitHub Secrets and Variables. Don't edit by hand:",
             "# change the secret in GitHub and deploy again."]
    lines += [f"{name}='{value}'" for name, value in values.items()]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--names", action="append", default=[], type=Path, help="example file whose names to pass")
    parser.add_argument("--defaults", action="append", default=[], type=Path, help="example file with names, defaults and required marks")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="a value computed by the workflow")
    args = parser.parse_args()

    secrets = json.loads(os.environ.get("SECRETS_JSON") or "{}")
    variables = json.loads(os.environ.get("VARS_JSON") or "{}")
    fixed = dict(item.split("=", 1) for item in args.set)
    values, problems = build(args.names, args.defaults, secrets, variables, fixed)
    if problems:
        for problem in problems:
            print(f"::error::{problem}")
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(render(values))
    print(f"Wrote {len(values)} settings: {', '.join(sorted(values))}")  # names only, never values
    return 0


if __name__ == "__main__":
    sys.exit(main())
