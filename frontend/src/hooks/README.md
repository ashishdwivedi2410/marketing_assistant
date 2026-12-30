# hooks

| File | What it does |
| --- | --- |
| `useAsync.js` | `useAsync(load, deps)` runs `load()` and returns `{ data, error, loading, reload, setData }`. `reload({ quiet: true })` refreshes without showing the loading state. An older answer never overwrites a newer one. |
| `usePolling.js` | `usePolling(callback, ms, active)` calls `callback` every `ms` while `active` is true. Pages use it to refresh while agents are working on a post. |
