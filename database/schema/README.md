# schema

The tables as plain Postgres SQL, one file per area. **Generated from `../models`; don't edit by hand.**

| File | Tables |
| --- | --- |
| `01_users_workspaces.sql` | workspaces, users |
| `02_social_accounts.sql` | connected_accounts, oauth_states, webhook_events |
| `03_content_pipeline.sql` | jobs |
| `04_agent_runs.sql` | agent_runs |
| `05_llm_usage.sql` | llm_usage |
| `06_research.sql` | research_snapshots |
| `07_analytics.sql` | post_metrics |
| `08_agent_settings.sql` | agent_settings |

Use them to read the schema, review changes, or hand to a DBA. To create or change a real database, use the migrations in `../migrations`.

Refresh after changing a model (from the repo root): `python -m database.models.schema_sql`. A backend test fails if these files are out of date.
