# video providers

Video takes minutes, so these work in two steps: `start()` returns a job id, and `status()` is polled until the job is done. The worker `poll_video_job` (in `app/workers/jobs.py`) does the polling and copies the finished file to storage.

| File | Name | Notes |
| --- | --- | --- |
| `runway.py` | `runway` | Text-to-video, or image-to-video when an image is given. `9:16` becomes `720:1280`. Runway also hosts other models (such as Veo 3.1), which you can pick with `RUNWAY_MODEL` or a per-agent model. Output links expire within 24–48 hours, so set up S3. |
| `kling.py` | `kling` | Kling's current API (model in the URL, API key login, `KLING_BASE_URL` defaults to the global endpoint). Text-to-video in 9:16, or image-to-video when an image is given. Clips are 3–30 seconds at `KLING_RESOLUTION`. `KLING_MODEL`: `kling-4.0` (default), `kling-4.0-flash` (faster, 720p) or `kling-4.5-preview`. Kling keeps results for 30 days. |
| `veo.py` | `veo` | Google's Veo, through the Gemini API key or Vertex AI (`GOOGLE_CLOUD_PROJECT`). **`VEO_MODEL` must be set.** Google has shut down older Veo preview models on the Gemini API, so pick a model your account can use. You can also reach Veo through Runway instead. |

Default for the B-Roll agent: `kling`, falling back to `runway`.
