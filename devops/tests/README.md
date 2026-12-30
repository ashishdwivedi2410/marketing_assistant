# tests

| File | What it checks |
| --- | --- |
| `test_write_env.py` | `write_env.py` writes only known names, lets a secret win over a variable, keeps `$` literal, never prints values, makes the file owner-only, and stops on missing or unsafe values |

Run from the repo root: `python -m pytest -q devops/tests`. GitHub Actions runs it with the other tests.
