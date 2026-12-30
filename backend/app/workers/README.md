# workers

Work that takes too long for a web request.

| File | What it does |
| --- | --- |
| `queue.py` | `enqueue(services, job_name, at=None, **args)`; `at` delays the job until a unix time. With `QUEUE_ENABLED=true` it sends the job to Redis. With `false` it runs the job as a background task inside the API process. |
| `jobs.py` | The jobs themselves |
| `worker.py` | The worker process: `arq app.workers.worker.WorkerSettings` |

| Job | When it runs | What it does |
| --- | --- | --- |
| `run_pipeline_job` | A job is created, approved, or changes are requested; and again at a scheduled posting time | Calls `ai-agents/orchestrator/master_orchestrator.run_pipeline(job, services)`, saves the state it returns, and schedules any follow-ups it asks for (`resume_at`, `enqueue`). If ai-agents isn't there yet, the job waits as `waiting_for_agents`. |
| `poll_video_job` | After an agent starts a Runway/Veo video | Polls until done, copies the video to S3, saves it in the job state |
| `publish_post` | Manually, to post a job right now | Posts to each platform on the job. One failing platform doesn't stop the others. The same code (`publish_job`) is what the Uploader agent uses. |
| `pull_post_metrics` | Analytics agent (1h, 24h, 7d after posting) | Saves views, likes and comments per post |

Use Redis + the worker in production, together with the Postgres store. The in-memory store can't be shared between processes.
