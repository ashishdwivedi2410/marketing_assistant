# tests

| File | What it checks |
| --- | --- |
| `test_write_env.py` | `write_env.py` writes only known names, lets a secret win over a variable, keeps `$` literal, never prints values, makes the file owner-only, and stops on missing or unsafe values |

| `test_check_keys.py` | `check_keys.py` skips keys that aren't set, reads each platform's answer correctly (Google, Meta, TikTok, Reddit, HeyGen, the webhook token), turns errors into failures, hides keys, and uses the same values as the deploy |

Run from the repo root: `python -m pytest -q devops/tests`. GitHub Actions runs it with the other tests.