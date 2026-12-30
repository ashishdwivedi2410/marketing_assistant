# frontend

The dashboard for marketing-driver: start posts, watch the 30 agents work, review and approve videos, connect accounts, and pick which AI model each agent uses. React 19 + Vite + Tailwind CSS 4, talking only to the backend.

## Run it

```bash
cd frontend
npm install
cp .env.example .env        # VITE_API_URL=http://localhost:8000
npm run dev                 # http://localhost:5173
```

The backend must be running, and its `CORS_ORIGINS` must include the frontend's address (the default already allows `http://localhost:5173`). `npm run build` writes a static site to `dist/` that any static host can serve; set `VITE_API_URL` before building.

## Pages

| Page | Path | What you do there |
| --- | --- | --- |
| Login | (shown when signed out) | Sign in or create an account |
| Dashboard | `/` | See posts waiting for approval and where the latest post is |
| Pipeline | `/pipeline`, `/pipeline/:jobId` | Start a post; follow each agent; read the script, scenes, research and agent log |
| Approval desk | `/approval` | Watch the video, check the words and cover, then approve, request changes, or reject |
| Calendar | `/calendar` | Upcoming posting times and what's been posted |
| Agents | `/agents` | All 30 agents by team, with their AI model |
| Analytics | `/analytics` | Post results, AI model use and cost by agent and provider, rising topics |
| Integrations | `/integrations` | Connect YouTube, Instagram, TikTok, Facebook, Shopify and the rest |
| Settings | `/settings` | See which AI providers have keys, test them, and set each agent's model and backup |

## Look and feel

The colours come from the six teams in the agent diagram, and each team keeps its colour everywhere: blue Researcher, amber Competitor, violet Script & Hook, pink Video Gen, cyan Editor, green Approval. The base is a deep navy. The one bold element is the team board, the six columns of agents that light up as each one finishes. Everything else is flat and quiet. There's one font, Archivo, used condensed for headings and at normal width for text.

It works down to phone width, has visible keyboard focus and a skip link, and turns off animation when the system asks for reduced motion.

## Folders

| Folder | What's in it |
| --- | --- |
| `src/pages/` | One file per page |
| `src/components/` | The layout, team board, status badges, video preview, new-post form, small UI pieces |
| `src/services/` | `api.js` (every backend call) and `format.js` (display helpers) |
| `src/hooks/` | Data loading and polling |
| `src/store/` | The signed-in session |
| `public/` | Files served as they are (the favicon) |
