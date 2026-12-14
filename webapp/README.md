# FORMA — video form review (web app)

A phone-first front end for the G12 form-feedback study, wired to a FastAPI
service that owns the heavy pipeline. The browser uploads a clip, polls a job,
and renders the pipeline session: per-rep counts, gate failures, feedback with
provenance, privacy state and limitations. **No pose estimation or form model
runs in the browser.**

The live camera uses the same rule. The browser captures JPEG frames and draws
the keypoints it is given; the pose model and rep tracker run on the service
over a WebSocket. If the service is unavailable the page says so and draws no
skeleton. It never substitutes a mock overlay.

There are two service modes:

| Mode | What it does | When to use |
|---|---|---|
| `replay` (default) | Ignores the upload, deletes it immediately, and returns a recorded session from `work/live_sessions/`. | Reviewing the interface without a GPU. Clearly labelled as a replay in the UI. |
| `real` | Streams the upload to a background worker that shells out to `code/live_pipeline.py`. | The GPU host with a validated detector under `work/form_model/<exercise>/`. |

`replay` never claims the uploaded clip was analysed. The result carries a
`replayNote` and the UI renders it. It also only replays a recording of the
same movement: when no recording for the requested exercise exists, the job
fails with a clear message and lists the movements that are available, rather
than borrowing a different movement's session.

## Live camera

`/review/live` captures from the camera and sends JPEG frames over
`/api/live/stream`. The service runs the same `PoseEstimator` and `RepTracker`
as `code/live_pipeline.py`, and returns COCO-17 keypoints, the joint angle, the
rep count and any completed-rep verdict. The browser only captures and draws.

Protocol, one frame in flight at a time:

1. Client opens the WebSocket and sends `{"type":"start","exercise":"lat_pulldown"}`.
2. Server replies `ready` with the device, pose model, `formScoring`, `maxFps`
   and a privacy note. A missing pipeline or pose model is an `error` here.
3. Client sends binary JPEG frames. Each gets one `frame` reply: normalised
   keypoints `[x, y, confidence]`, `detected`, `reps`, `angle`, `poseMs`, `fps`,
   `newReps`, plus `cues` and `stance` for live coaching.
4. Client sends `{"type":"stop"}`; the server flushes the final rep and replies
   `end` with totals.

Keeping one frame in flight stops a slow link building a backlog, so the overlay
tracks the newest picture rather than lagging behind it.

### Live coaching cues

Every frame carries coaching text computed on the service from the same
keypoints the browser draws. The browser renders it and never invents it.

- `stance` is `{state, label, metrics}` where `state` is `ok`, `adjust` or
  `unknown`.
- `cues` is a list of `{id, text, tone}` where `tone` is `fix`, `good` or
  `info`. Examples are "please step a little closer", "bring your chest up and
  stack your shoulders over your hips", or a movement-specific setup reminder.
- Cues are held for about 1.2 seconds so a joint flickering in and out of view
  does not make the text jump. They are guidance, not a form verdict; the
  verdict stays with the validated detector.

**What the pose host needs.** The vision stack from
`webapp/backend/requirements-live.txt` and the pose weights
(`code/yolo11n-pose.pt`, or set `AGON_LIVE_POSE_MODEL`). Install the CUDA build
of PyTorch first, then the rest:

```powershell
cd webapp/backend
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements-live.txt
$env:AGON_MODE = 'real'
$env:AGON_LIVE_DEVICE = '0'          # or 'cuda:0'
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

On CPU it works but is several times slower; expect roughly 24–50 ms per frame
at `imgsz=640` for `yolo11n-pose`.

**Form verdicts on a live rep.**

- The validated one-class detector is used when it can be built for the
  movement. Caches live under `work/live_detectors/`; `work/form_model/` is
  never written by the live path.
- A rep that fails a quality gate (too little movement, bad viewpoint, lost
  tracking, out of frame) is `unscored` and shows only the gate message.
- If no detector can be built, reps are still counted and no verdict is
  invented. The page labels this "rep count only".
- Form scoring can be turned off with `AGON_LIVE_FORM_SCORING=0`.

**Privacy.** Live frames are decoded and analysed in memory and are dropped
after the reply. This build does not write them to disk. That is a narrower
promise than "nothing leaves the phone": the frames do go to the pose host.

## Layout

```
webapp/
  backend/
    app/
      config.py        environment switches and paths
      main.py          FastAPI routes, live WebSocket, SPA static serving
      models.py        request/response shapes
      pipeline.py      replay and real job runners
      live.py          live pose service, rep tracker and WebSocket protocol
      rating.py        blind review package, integrity guard, CSV export
      session_io.py    parses reps.csv / feedback.jsonl / summary.json
      store.py         job persistence
    tests/             17 tests (replay mode, no GPU, fake live session)
    requirements.txt
    requirements-live.txt   vision stack for the pose host
    pytest.ini
  frontend/            React + Vite + Tailwind source (received FORMA app, cleaned)
    src/lib/api.ts     typed API client
    src/lib/livePose.ts  typed live-pose WebSocket client
    src/pages/         Review, ReviewUpload, ReviewLive, Processing, AdminOverview, AdminReviewer
    dist/              built production bundle (served by the backend)
  scripts/             run/build/test helpers
```

Runtime data (jobs, uploads, logs) is written under
`backend/data/`. It is disposable and is not part of the source.

## Quick start (this machine)

The GPU virtual environment already has the backend dependencies:

```powershell
# backend on http://127.0.0.1:8000, replay mode
$env:AGON_MODE = 'replay'
& 'C:\Users\User\AppData\Local\Temp\opencode\gpu_venv\Scripts\python.exe' `
    -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run it from `webapp/backend`. Then open <http://127.0.0.1:8000/>. The backend
serves the built front end, so no Node process is needed for a demo.

Windows one-click launchers at the package root:

| Launcher | What it does |
| --- | --- |
| `start.cmd` | Replay mode: no GPU needed, uploads are not analysed. |
| `start-real.cmd` | Real mode: YOLO pose + form detector + Qwen2-VL on the GPU, `AGON_VLM_ON=every-rep`. |
| `start-phone.cmd` | Serves the live camera over HTTPS for a phone on the same Wi-Fi. |

Convenience wrappers (PowerShell):

```powershell
./scripts/run-backend.ps1                 # replay mode
./scripts/run-backend.ps1 -Mode real      # GPU host
./scripts/run-frontend.ps1                # Vite dev server on :5173
./scripts/build-frontend.ps1              # rebuild frontend/dist
./scripts/test-backend.ps1                # pytest
```

`run-backend.ps1` defaults to `python` on `PATH`; pass `-PythonPath` to point at
a specific interpreter.

### Check it on an iPhone (live camera)

The default bind is `127.0.0.1`, which only this machine can reach. The camera
page (`ReviewLive`) uses `getUserMedia`, and iPhone Safari only allows that on
HTTPS with a certificate the phone trusts. `start-phone.cmd` handles this: it
binds all interfaces, serves HTTPS, and generates a local CA + server
certificate under `certs/` on first run.

```powershell
# package root
./start-phone.cmd
# or manually:
$env:FORMA_HOST = '0.0.0.0'
$env:FORMA_HTTPS = '1'
python start.py
```

Then on the iPhone (same Wi-Fi):

1. Open the printed `https://<pc-lan-ip>:8000/` and pass the warning
   (Show Details > visit this website).
2. Open `https://<pc-lan-ip>:8000/local-ca.crt` and install the profile.
3. Settings > General > About > Certificate Trust Settings > enable full trust
   for "FORMA local CA".
4. Reload the app; the camera page now prompts for permission.

The CA endpoint serves only the public certificate; `certs/forma-ca-key.pem`
and `certs/forma-key.pem` stay on the machine. If the PC's LAN address changes,
delete `certs/` and restart so the certificate covers the new address.

Allow Python through Windows Firewall when prompted, or add a one-time rule in
an Administrator prompt:

```powershell
netsh advfirewall firewall add rule name="FORMA 8000" dir=in action=allow protocol=TCP localport=8000
```

Uploading a recorded clip works over HTTPS too, and needs no camera
permission. Some guest/public Wi-Fi networks block phone-to-PC traffic.

## Front-end development

The Vite dev server proxies `/api` to `http://127.0.0.1:8000`, so run the
backend first, then:

```powershell
cd webapp/frontend
npm install
npm run dev        # http://127.0.0.1:5173
```

Build for production with `npm run build`; the output lands in
`frontend/dist/` and is served by FastAPI. Client-side routes (`/review`,
`/admin/reviewer`, …) fall back to `index.html` in production; API paths and
missing assets still return 404.

Node 24 is what this repo was built with. Use `npm.cmd` if PowerShell refuses to
run `npm.ps1`.

## Deploying the front end (Vercel)

The front end is a static Vite SPA and can be hosted separately from FastAPI.
Set the Vercel project root to `webapp/frontend`; `vercel.json` there rewrites
unknown routes to `index.html`.

Vercel cannot host the review service: uploads shell out to the GPU pipeline and
the live screen needs a WebSocket, which a static/serverless host does not
provide. Host FastAPI on the GPU machine (HTTPS, publicly reachable) and set this
build-time variable in Vercel:

| Variable | Meaning |
|---|---|
| `VITE_API_BASE_URL` | Public `https://` origin of the review service, for example `https://forma-api.example.com`. Leave empty when FastAPI serves the built files itself. |

The API client uses `<origin>/api`, and the live client converts the same origin
to `wss://` for `/api/live/stream`. Without `VITE_API_BASE_URL`, the deployed UI
loads but every data request fails with the service-unavailable message; it does
not invent sessions or skeletons.

```powershell
cd webapp/frontend
npx vercel          # preview
npx vercel --prod   # production
```

## Environment variables

All paths have working defaults relative to the repository root.

| Variable | Default | Meaning |
|---|---|---|
| `AGON_MODE` | `replay` | `replay` or `real`. |
| `AGON_RATING_DIR` | `work/rating_round_validated` | Blind review package. |
| `AGON_INTEGRITY_JSON` | `work/eval_metrics/rating_package_integrity.json` | Integrity report. |
| `AGON_ANSWERS_CSV` | `work/eval_metrics/web_review_answers.csv` | Reviewer answers. |
| `AGON_REQUIRE_SOURCE_FILES` | `1` if `data/recorded` exists, else `0` | Treat a missing scored-source file as an integrity failure. The recorded source videos do not ship with the app, so this auto-relaxes on a fresh machine; the R12 folder rule still runs. |
| `AGON_ADMIN_TOKEN` | empty | If set, admin/export endpoints require `X-Admin-Token`. |
| `AGON_CORS_ORIGINS` | localhost/127.0.0.1:5173, :4173 | Dev origins. |
| `AGON_MAX_UPLOAD_MB` | `200` | Upload size cap. |
| `AGON_REPLAY_DELAY_S` | `4.0` | Simulated stage delay. |
| `AGON_REPLAY_SESSION` | empty | Force a specific recorded session folder. |
| `AGON_PYTHON` | current interpreter | Python used for the real worker. |
| `AGON_LIVE_PIPELINE` | `code/live_pipeline.py` | Real pipeline entry point. |
| `AGON_GOOD_ROOT` | repo root | Passed to the worker as `--good-root`. |
| `AGON_POSE_MODEL` | `yolo11n-pose.pt` | Pose weights. |
| `AGON_DEVICE` | empty | Worker `--device` (e.g. `cuda:0`). |
| `AGON_VLM` | `none` | Vision model backend for the worker. |
| `AGON_VLM_ON` | `flagged` | When to call the VLM. |
| `AGON_JOB_TIMEOUT_S` | `1800` | Real-worker timeout. |
| `AGON_LIVE_POSE_MODEL` | `AGON_POSE_MODEL` (`yolo11n-pose.pt`) | Weights for the live pose service. A bare name is resolved against `code/`. |
| `AGON_LIVE_DEVICE` | `AGON_DEVICE` | Live device, e.g. `0` or `cuda:0`. Empty chooses automatically. |
| `AGON_LIVE_IMGSZ` | `640` | Pose input size. Lower is faster and less precise. |
| `AGON_LIVE_MAX_FPS` | `12` | Client frame-send ceiling. |
| `AGON_LIVE_FORM_SCORING` | `1` | `0` counts reps without per-rep form verdicts. |
| `AGON_LIVE_FORM_FPR` | `0.05` | Target false-positive rate for the one-class detector threshold. |
| `AGON_LIVE_DETECTOR_DIR` | `work/live_detectors` | Cache for live detector builds. |

`real` mode refuses a movement with no validated detector folder under
`work/form_model/` instead of guessing.

## API

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/health` | Mode, pipeline presence, detectors. |
| `POST` | `/api/sessions` | Multipart upload (`file`, `exercise`, `faceMask`, `consent`). Returns a job. |
| `GET` | `/api/sessions?limit=N` | Recent jobs. |
| `GET` | `/api/sessions/{id}` | Poll a job; includes the session when done. |
| `DELETE` | `/api/sessions/{id}` | Admin. |
| `GET` | `/api/samples` / `/api/samples/{name}` | Recorded pipeline sessions. |
| `GET` | `/api/review/overview` | Blind queue summary. |
| `GET` | `/api/review/items` | Blind items (no group, score or key fields). |
| `GET` | `/api/review/items/{id}/clip` · `/picture` | Masked blind media. |
| `POST` | `/api/review/answers` | Binary verdict (`correct`/`incorrect`). |
| `GET` | `/api/review/export.csv` | Admin; answers as CSV (formula-safe). |
| `GET` | `/api/admin/summary` | Admin; counts, integrity, sessions. |
| `POST` | `/api/admin/integrity/refresh` | Admin; rewrite the integrity report. |
| `WS` | `/api/live/stream` | Live pose + rep counting. JSON start/stop, binary JPEG frames in, keypoints and reps out. |

Interactive docs are at `/docs`.

## Blind review and integrity

- The reviewer shows a masked clip and the feedback text, and records a binary
  `correct` / `incorrect` verdict. It never shows the group label, rating key,
  scores or provenance status.
- An item that fails the package integrity check is withheld from the queue and
  its media returns 404. **R12** is currently withheld: its clip resolves inside
  the incorrect folder, so it is not the scored source. The UI reports only the
  count of withheld items, never a reason that invites a verdict anyway.
- Reviewer names and verdicts are stored server-side and exported as CSV. The
  export neutralises spreadsheet formulas.
- Set `AGON_ADMIN_TOKEN` before exposing the admin endpoints beyond localhost.

## Reporting rules the UI keeps

- Every rate is shown as a count next to its denominator.
- **No percentage** is printed for deadlift or pull up; they are counts-only.
- Curl detection is reported as **8/11**, never as a percentage.
- Lat pulldown detection is **10/11**.
- The app states its limitations: 2D pose only, not a diagnosis, not medical
  advice, and replay results are not analyses of the uploaded clip.

## Tests

```powershell
cd webapp/backend
python -m pytest -q
```

The suite forces replay mode and a temporary answers CSV, so it never touches
`work/form_model`, the rating key, or the real evaluation outputs. The live
tests use a fake session and a stubbed JPEG decoder, so they run without a GPU,
PyTorch or the pose weights.
