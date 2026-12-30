# src

| Path | What it is |
| --- | --- |
| `main.jsx` | Starts React with the router |
| `App.jsx` | The routes. Shows the Login page when signed out, otherwise the app inside `Layout` |
| `index.css` | Tailwind, the Archivo font, and the colour tokens (`ink`, `panel`, `line`, `text`, `muted`, and team colours `t1` to `t6`) |
| `pages/` | One file per page |
| `components/` | Pieces shared by pages |
| `services/` | Backend calls and formatting helpers |
| `hooks/` | `useAsync`, `usePolling` |
| `store/` | The signed-in session |

Data flows one way: a page calls `api.*` (through `useAsync`), shows the result, and calls `reload()` after a change. Pages poll every few seconds while agents are working on a post.
