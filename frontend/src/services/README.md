# services

| File | What it is |
| --- | --- |
| `api.js` | Every backend call (`api.jobs()`, `api.approve(id)`, ...). Adds the login token, turns backend errors into readable messages (`ApiError`), and signs out when the login expires (HTTP 401) |
| `format.js` | Display helpers: platform names, job status labels, `jobTitle()`, `timeAgo()`, `dateTime()`, `money()`, `number()` |

The backend address comes from `VITE_API_URL` (default `http://localhost:8000`). If the backend can't be reached, calls fail with a message that says which address was tried.
