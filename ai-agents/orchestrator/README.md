# orchestrator

The master orchestrator: decides what to run for a job, and runs it in the right order.

| File | What it does |
| --- | --- |
| `master_orchestrator.py` | `run_pipeline(job, services)`, called by the backend worker. Picks the phase from the job state and returns the next job status plus the state changes. |
| `graph.py` | Runs agents from their `connect.py`: teams in order, agents in "waves" by `depends_on` (same wave = at the same time), the Scorer → Writer loop (at most 2 retries), and failure handling. Also works out what depends on what for fix runs. |
| `state.py` | The shared pipeline state: the inputs a job can be given, the keys the backend writes, and what's saved back. |

## Phases

| Phase | Chosen when | Runs |
| --- | --- | --- |
| create | `approval_status` is empty | teams 01-05, then Schedule → Desk |
| fix | `approval_status` = `changes_requested` | Fixes → the agents in its plan and everything downstream of them → Schedule → Desk |
| publish | `approval_status` = `approved` | Uploader → Analytics |

## What `run_pipeline` returns to the backend

```json
{"status": "awaiting_approval | published | scheduled | failed",
 "state": {"...": "keys this run added or changed"},
 "note": "one line for the job history",
 "resume_at": 1767000000,
 "enqueue": [{"name": "pull_post_metrics", "at": 1767003600, "kwargs": {"job_id": "..."}}]}
```

If a critical agent fails, the status is `failed`, the note names the agent and the error, and everything done before the failure is still saved.

Each agent run is recorded in `state.agent_log` (agent, ok, seconds, error, note), which the frontend's Agents page can show.
