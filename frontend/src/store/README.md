# store

| File | What it does |
| --- | --- |
| `authStore.js` | The signed-in session (login token + user), saved in `localStorage` so a page refresh keeps you signed in. `useSession()` re-renders when it changes; `sessionStore.set()` signs in, `sessionStore.clear()` signs out. |

It's built on React's `useSyncExternalStore`, with no extra library. If the app grows more shared state, add it here the same way, or switch to a library like Zustand.

Note: a token in `localStorage` can be read by any script on the page. Keep third-party scripts off the dashboard, or move to an httpOnly cookie in the backend if you need stricter security.
