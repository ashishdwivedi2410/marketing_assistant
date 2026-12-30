"""The server's .env is built only from known names, with secrets winning, and bad values stopped."""

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "devops" / "scripts" / "write_env.py"
sys.path.insert(0, str(SCRIPT.parent))

from write_env import build, parse_example  # noqa: E402

GOOD = {
    "JWT_SECRET": "j" * 64,
    "TOKEN_ENCRYPTION_KEY": "k" * 44,
    "POSTGRES_PASSWORD": "abc123def456",
    "ACME_EMAIL": "me@example.com",
    "OPENAI_API_KEY": "sk-test",
    "XAI_API_KEY": "xai-$weird-but-fine",
    "EC2_SSH_KEY": "-----BEGIN OPENSSH PRIVATE KEY-----",
}
VARS = {"S3_BUCKET": "md-files", "GROK_MODEL": "grok-4.7", "OPENAI_API_KEY": "loses-to-the-secret"}


def run(tmp_path, secrets=GOOD, variables=VARS):
    out = tmp_path / "server.env"
    env = {**os.environ, "SECRETS_JSON": json.dumps(secrets), "VARS_JSON": json.dumps(variables)}
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--out", str(out), "--names", str(ROOT / "backend" / ".env.example"),
         "--defaults", str(ROOT / "devops" / "env" / "production.env.example"),
         "--set", "IMAGE_OWNER=me", "--set", "IMAGE_TAG=abc123"],
        env=env, capture_output=True, text=True, check=False,
    )
    return result, out


def test_builds_env_from_known_names_only(tmp_path):
    result, out = run(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    text = out.read_text()
    assert "OPENAI_API_KEY='sk-test'" in text                 # the secret wins over the variable
    assert "S3_BUCKET='md-files'" in text and "GROK_MODEL='grok-4.7'" in text
    assert "DOMAIN='livetestingserver.com'" in text            # default from production.env.example
    assert "IMAGE_TAG='abc123'" in text
    assert "XAI_API_KEY='xai-$weird-but-fine'" in text         # single quotes keep "$" literal for Compose
    assert "EC2_SSH_KEY" not in text                           # deploy-only secrets stay in GitHub
    assert "ENVIRONMENT" not in text and "STORE_BACKEND" not in text  # backend's local defaults aren't copied
    assert stat.S_IMODE(out.stat().st_mode) == 0o600
    assert "sk-test" not in result.stdout                      # the log lists names, never values


def test_stops_when_required_values_are_missing_or_bad(tmp_path):
    secrets = {**GOOD, "POSTGRES_PASSWORD": "has@symbols", "JWT_SECRET": "short"}
    secrets.pop("ACME_EMAIL")
    result, out = run(tmp_path, secrets, {"OPENAI_API_KEY": "x"})
    assert result.returncode == 1 and not out.exists()
    assert "ACME_EMAIL is required" in result.stdout and "S3_BUCKET is required" in result.stdout
    assert "POSTGRES_PASSWORD may only use" in result.stdout and "JWT_SECRET must be" in result.stdout


def test_quotes_are_refused():
    values, problems = build([], [], {"OPENAI_API_KEY": "it's"}, {}, {})
    assert values == {} and not problems  # unknown name: ignored
    path = ROOT / "devops" / "env" / "production.env.example"
    _, problems = build([], [path], {**GOOD, "S3_BUCKET": "a'b"}, {}, {})
    assert any("quote" in p for p in problems)


def test_example_parsing():
    rows = {name: (value, required) for name, value, required in parse_example(ROOT / "devops" / "env" / "production.env.example")}
    assert rows["DOMAIN"] == ("livetestingserver.com", True)
    assert rows["S3_REGION"] == ("ap-south-1", False)
    assert rows["JWT_SECRET"] == ("", True)
