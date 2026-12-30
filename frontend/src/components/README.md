# components

| File | What it is |
| --- | --- |
| `Layout.jsx` | The app frame: navigation (a menu on phones), the approval count badge, sign out |
| `TeamBoard.jsx` | The six teams and their agents, lit up from the job's `agent_log`: done, skipped, failed, waiting, or after review. Its columns follow its own width (6, 3 or 2) |
| `teams.js` | The six teams in order with their colours, and `agentStates()`, which turns the agent log into a state per agent |
| `StatusBadge.jsx` | A job status as a small labelled pill |
| `MediaPreview.jsx` | Plays a job's video or shows its cover. It first asks the backend for a short-lived link, because `<video>` can't send the login token |
| `NewJobForm.jsx` | The "New post" form: topic, platforms, niche, country, time zone, competitor YouTube channels and X accounts, post as soon as it's approved |
| `ui.jsx` | Small pieces: `PageHeader`, `Section`, `Panel`, `Button`, `Notice`, `Loading`, `Empty`, `Field` |

Team colours are set per team as the CSS variable `--team`, and used with Tailwind's `bg-(--team)` and `text-(--team)`.
