# FORMA web front end

Phone-first UI for the G12 video form-review study. This repository is the
static front end only; all pose estimation, repetition counting and form
scoring run in the FastAPI review service.

## Local development

```powershell
npm install
npm run dev      # http://127.0.0.1:5173, proxies /api to 127.0.0.1:8000
npm run build    # production build in dist/
```

Start the FastAPI backend first. It normally serves the built `dist/` itself,
so the packaged app needs no separate web server.

## Deploying to Vercel

The project is connected to this repository, so pushes to `main` deploy
automatically. Build settings are pinned in `vercel.json` (Vite, `npm run
build`, output `dist`).

Vercel hosts the UI only. It cannot run the GPU pipeline or the live-pose
WebSocket. Point the build at the public HTTPS origin of the review service:

| Variable | Meaning |
|---|---|
| `VITE_API_BASE_URL` | `https://` origin of the FastAPI service, e.g. `https://forma-api.example.com`. Leave empty when FastAPI serves the app itself. |

The API client calls `<origin>/api`; the live client converts the same origin to
`wss://` for `/api/live/stream`. Without this variable the deployed UI loads but
shows the service-unavailable state instead of inventing data.
