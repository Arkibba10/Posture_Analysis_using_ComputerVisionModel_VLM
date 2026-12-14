"""HTTP surface for the FORMA review service.

The browser only ever talks to this service. Pose estimation, the form model and
the vision model stay on the GPU host (or, in replay mode, in recorded session
folders). Uploads are streamed to disk and processed by a background thread.
"""

from __future__ import annotations

import asyncio
import csv
import json
import re
import shutil
import tempfile
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    Header,
    HTTPException,
    Query,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import config, live, pipeline, rating
from .models import (
    HealthOut,
    JobOut,
    ReviewAnswerIn,
    ReviewItemOut,
    ReviewOverviewOut,
    SampleOut,
    SessionOut,
)
from .session_io import parse_session_dir
from .store import list_jobs, load_job

ITEM_ID = re.compile(r"^R\d{2}$")


@asynccontextmanager
async def lifespan(_: FastAPI):
    config.ensure_dirs()
    pipeline.recover_interrupted_jobs()
    yield


app = FastAPI(
    title="FORMA review service",
    version="0.1.0",
    description=(
        "Upload a clip, poll a job, read a pipeline session. The browser never runs "
        "pose estimation or the form model."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Admin-Token"],
    expose_headers=["Content-Disposition"],
)


def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    if config.ADMIN_TOKEN and x_admin_token != config.ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Admin token required.")


def _uploaded_clip(payload: dict) -> Path | None:
    """The stored upload for a real-mode job, if it is still on disk.

    Only files under the service's own upload directory are ever served. A
    replay session points at a recorded clip elsewhere, which is intentionally
    not exposed through this endpoint.
    """
    session = payload.get("session")
    candidates = [
        payload.get("sourcePath"),
        session.get("source") if isinstance(session, dict) else None,
    ]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(str(candidate))
        if path.suffix.lower() not in config.ALLOWED_SUFFIXES:
            continue
        try:
            resolved = path.resolve()
            resolved.relative_to(config.UPLOAD_DIR.resolve())
        except (OSError, ValueError):
            continue
        if resolved.is_file():
            return resolved
    return None


def _processed_clip(payload: dict) -> Path | None:
    """The rendered preview (face masked, skeleton drawn) for a finished job.

    Only files under the service's own session-output directory are served, so a
    crafted job record cannot expose an arbitrary file.
    """
    candidate = payload.get("processedPath")
    if not candidate:
        return None
    path = Path(str(candidate))
    if path.suffix.lower() != ".mp4":
        return None
    try:
        resolved = path.resolve()
        resolved.relative_to(config.JOBS_SESSION_DIR.resolve())
    except (OSError, ValueError):
        return None
    if resolved.is_file():
        return resolved
    return None


def _job_out(payload: dict) -> JobOut:
    job = JobOut(**payload)
    if _uploaded_clip(payload) is not None:
        job.clipUrl = f"/api/sessions/{job.id}/clip"
    if _processed_clip(payload) is not None:
        job.processedUrl = f"/api/sessions/{job.id}/processed"
    return job


@app.get("/api/health", response_model=HealthOut)
def health() -> HealthOut:
    detectors = sorted(
        path.name
        for path in (config.WORK_DIR / "form_model").glob("*")
        if path.is_dir() and (path / "rep_scores.csv").exists()
    )
    note = (
        "Replay mode: uploaded clips are not analysed. Jobs return a recorded pipeline "
        "session so the interface can be reviewed."
        if config.MODE == "replay"
        else "Real mode: uploads are sent to the GPU pipeline."
    )
    return HealthOut(
        status="ok",
        mode=config.MODE,  # type: ignore[arg-type]
        pipelineFound=config.LIVE_PIPELINE.exists(),
        ratingPackageFound=(config.RATING_DIR / "rating_items.csv").exists(),
        detectors=detectors,
        note=note,
    )


@app.post("/api/sessions", response_model=JobOut, status_code=202)
async def create_session(
    file: UploadFile = File(...),
    exercise: str = Form(...),
    faceMask: bool = Form(True),
    consent: bool = Form(...),
) -> JobOut:
    if not consent:
        raise HTTPException(
            status_code=400,
            detail="Consent is required before a clip can be uploaded.",
        )
    if exercise not in config.WEB_TO_PIPELINE:
        raise HTTPException(status_code=422, detail="Unsupported movement.")
    if config.MODE == "real" and not pipeline.supported_in_real_mode(exercise):
        raise HTTPException(
            status_code=422,
            detail=(
                "No validated detector is installed for this movement on this host. "
                "The service will not guess. Use a movement with a folder under "
                "work/form_model, or run the train step first."
            ),
        )

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in config.ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=415,
            detail="Use MP4, MOV, WEBM, MKV or AVI. Other file types are refused.",
        )

    target = config.UPLOAD_DIR / f"upload_{uuid.uuid4().hex}{suffix}"
    written = 0
    try:
        with target.open("wb") as handle:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > config.MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            f"Clip is larger than {config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
                        ),
                    )
                handle.write(chunk)
    except HTTPException:
        target.unlink(missing_ok=True)
        raise
    except OSError as exc:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Could not store the upload: {exc}") from exc
    finally:
        await file.close()

    if written == 0:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The uploaded file was empty.")

    job = pipeline.start_job(
        web_exercise=exercise, upload_path=target, face_mask=faceMask
    )
    return job


@app.get("/api/sessions", response_model=list[dict])
def get_sessions(limit: int = Query(default=30, ge=1, le=200)) -> list[dict]:
    out: list[dict] = []
    for payload in list_jobs()[:limit]:
        session = payload.get("session") or {}
        out.append(
            {
                "id": payload.get("id"),
                "status": payload.get("status"),
                "stage": payload.get("stage"),
                "progress": payload.get("progress"),
                "message": payload.get("message"),
                "error": payload.get("error"),
                "createdAt": payload.get("createdAt"),
                "updatedAt": payload.get("updatedAt"),
                "mode": payload.get("mode"),
                "exercise": payload.get("exercise"),
                "title": payload.get("title"),
                "requestedExercise": payload.get("requestedExercise"),
                "faceMask": payload.get("faceMask"),
                "summary": session.get("summary"),
                "counts": session.get("counts"),
            }
        )
    return out


@app.get("/api/sessions/{job_id}/clip")
def get_session_clip(job_id: str) -> FileResponse:
    """Stream the uploaded clip back so the result page can show what was analysed."""
    if not re.fullmatch(r"ses_[A-Za-z0-9_]+", job_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    payload = load_job(job_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    path = _uploaded_clip(payload)
    if path is None:
        raise HTTPException(
            status_code=404,
            detail="No uploaded preview clip is stored for this session.",
        )
    return FileResponse(path)


@app.get("/api/sessions/{job_id}/processed")
def get_session_processed(job_id: str) -> FileResponse:
    """Stream the processed preview: face masked and skeleton over the body."""
    if not re.fullmatch(r"ses_[A-Za-z0-9_]+", job_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    payload = load_job(job_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    path = _processed_clip(payload)
    if path is None:
        raise HTTPException(
            status_code=404,
            detail="No processed preview is stored for this session.",
        )
    return FileResponse(path)


@app.get("/api/sessions/{job_id}", response_model=JobOut)
def get_session(job_id: str) -> JobOut:
    if not re.fullmatch(r"ses_[A-Za-z0-9_]+", job_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    payload = load_job(job_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    return _job_out(payload)


@app.delete("/api/sessions/{job_id}", dependencies=[Depends(require_admin)])
def delete_session(job_id: str) -> dict:
    if not re.fullmatch(r"ses_[A-Za-z0-9_]+", job_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    payload = load_job(job_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    (config.JOBS_DIR / f"{job_id}.json").unlink(missing_ok=True)
    shutil.rmtree(config.JOBS_SESSION_DIR / job_id, ignore_errors=True)
    return {"deleted": job_id}


# --------------------------------------------------------------- live camera


async def _safe_send(websocket: WebSocket, payload: dict) -> None:
    try:
        await websocket.send_json(payload)
    except Exception:
        pass


@app.websocket("/api/live/stream")
async def live_stream(websocket: WebSocket) -> None:
    """Live pose + rep counting over a WebSocket.

    Protocol: the client sends one JSON start message, then binary JPEG frames.
    Exactly one ``frame`` message is returned per frame. Keeping one frame in
    flight (the browser waits for the reply) stops a slow connection building a
    backlog, so the overlay always tracks the newest picture.
    """
    await websocket.accept()
    session: live.LiveSession | None = None

    try:
        first = await websocket.receive_json()
    except (WebSocketDisconnect, json.JSONDecodeError, RuntimeError):
        await websocket.close(code=1003)
        return

    if not isinstance(first, dict) or first.get("type") != "start":
        await _safe_send(
            websocket,
            {
                "type": "error",
                "code": "bad_start",
                "message": "The first message must be a start message.",
            },
        )
        await websocket.close(code=1003)
        return

    exercise = config.WEB_TO_PIPELINE.get(str(first.get("exercise") or ""))
    if exercise is None:
        await _safe_send(
            websocket,
            {
                "type": "error",
                "code": "unsupported_exercise",
                "message": "That movement is not one of the supported nine.",
            },
        )
        await websocket.close(code=1008)
        return

    try:
        session = await asyncio.to_thread(live.create_session, exercise)
    except live.LiveUnavailable as exc:
        await _safe_send(
            websocket,
            {"type": "error", "code": exc.code, "message": exc.message},
        )
        await websocket.close(code=1011)
        return
    except Exception as exc:  # pragma: no cover - defensive
        await _safe_send(
            websocket,
            {
                "type": "error",
                "code": "live_failed",
                "message": f"{type(exc).__name__}: {exc}",
            },
        )
        await websocket.close(code=1011)
        return

    await websocket.send_json(session.ready_payload())

    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break

            data = message.get("bytes")
            if data is not None:
                frame = live.decode_jpeg(data)
                if frame is None:
                    await websocket.send_json(
                        {
                            "type": "frame",
                            "n": session.index,
                            "keypoints": [],
                            "detected": False,
                            "error": "decode_failed",
                            "reps": int(session.stats["reps"]),
                        }
                    )
                    continue
                payload = await asyncio.to_thread(session.process, frame)
                await websocket.send_json(payload)
                continue

            text = message.get("text")
            if not text:
                continue
            try:
                control = json.loads(text)
            except json.JSONDecodeError:
                continue
            kind = control.get("type") if isinstance(control, dict) else None
            if kind == "stop":
                await websocket.send_json(session.summary())
                break
            if kind == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        pass
    except live.LiveUnavailable as exc:
        await _safe_send(
            websocket,
            {"type": "error", "code": exc.code, "message": exc.message},
        )
    except Exception as exc:  # pragma: no cover - defensive
        await _safe_send(
            websocket,
            {
                "type": "error",
                "code": "live_failed",
                "message": f"{type(exc).__name__}: {exc}",
            },
        )
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


# --------------------------------------------------------------- recorded samples


def _recorded() -> dict[str, Path]:
    if not config.LIVE_SESSIONS_DIR.is_dir():
        return {}
    return {
        path.name: path
        for path in config.LIVE_SESSIONS_DIR.iterdir()
        if path.is_dir() and (path / "summary.json").exists()
    }


@app.get("/api/samples", response_model=list[SampleOut])
def get_samples() -> list[SampleOut]:
    out: list[SampleOut] = []
    for name, path in sorted(
        _recorded().items(),
        key=lambda pair: (pair[1] / "summary.json").stat().st_mtime,
        reverse=True,
    ):
        session = parse_session_dir(path, mode="replay", session_id=name)
        if session:
            out.append(
                SampleOut(
                    id=name,
                    title=session.title,
                    exercise=session.exercise,
                    capturedAt=session.capturedAt,
                    counts=session.counts,
                    summary=session.summary,
                )
            )
    return out


@app.get("/api/samples/{name}", response_model=SessionOut)
def get_sample(name: str) -> SessionOut:
    recorded = _recorded()
    if name not in recorded:
        raise HTTPException(status_code=404, detail="Recorded session not found.")
    session = parse_session_dir(recorded[name], mode="replay", session_id=name)
    if session is None:
        raise HTTPException(status_code=500, detail="Recorded session could not be read.")
    return session


# ------------------------------------------------------------------- blind review


@app.get("/api/review/overview", response_model=ReviewOverviewOut)
def review_overview() -> ReviewOverviewOut:
    return rating.overview()


@app.get("/api/review/items", response_model=list[ReviewItemOut])
def review_items() -> list[ReviewItemOut]:
    items, _, _ = rating.load_package()
    return items


@app.get("/api/review/items/{item_id}/clip")
def review_clip(item_id: str) -> FileResponse:
    if not ITEM_ID.fullmatch(item_id):
        raise HTTPException(status_code=404, detail="Item not found.")
    entry = rating.package_paths().get(f"{item_id}:clip")
    if entry is None or not entry[0].is_file():
        raise HTTPException(status_code=404, detail="Clip not found.")
    return FileResponse(
        entry[0],
        media_type=entry[1],
        filename=f"{item_id}_clip.mp4",
        headers={"Cache-Control": "private, max-age=0"},
    )


@app.get("/api/review/items/{item_id}/picture")
def review_picture(item_id: str) -> FileResponse:
    if not ITEM_ID.fullmatch(item_id):
        raise HTTPException(status_code=404, detail="Item not found.")
    entry = rating.package_paths().get(f"{item_id}:picture")
    if entry is None or not entry[0].is_file():
        raise HTTPException(status_code=404, detail="Frame strip not found.")
    return FileResponse(
        entry[0],
        media_type=entry[1],
        filename=f"{item_id}_strip.jpg",
        headers={"Cache-Control": "private, max-age=0"},
    )


@app.post("/api/review/answers")
def submit_answer(answer: ReviewAnswerIn) -> dict:
    try:
        rating.save_answer(answer)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"saved": answer.itemId, "rater": answer.rater, "verdict": answer.verdict}


@app.get(
    "/api/review/export.csv",
    response_class=PlainTextResponse,
    dependencies=[Depends(require_admin)],
)
def export_review() -> Response:
    body = rating.export_csv()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    return Response(
        content=body,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="forma_review_{stamp}.csv"',
            "Cache-Control": "no-store",
        },
    )


# ----------------------------------------------------------------- evaluation


def _level2_rows() -> dict[str, dict[str, dict[str, str]]]:
    path = config.EVAL_DIR / "level2.csv"
    if not path.exists():
        return {}
    out: dict[str, dict[str, dict[str, str]]] = {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            exercise = str(row.get("exercise") or "")
            metric = str(row.get("metric") or "")
            if exercise and metric:
                out.setdefault(exercise, {})[metric] = row
    return out


def _count(rows: dict[str, dict[str, str]], metric: str) -> tuple[int, int] | None:
    row = rows.get(metric)
    if not row:
        return None
    try:
        return int(float(row.get("count") or 0)), int(float(row.get("trials") or 0))
    except ValueError:
        return None


@app.get("/api/admin/summary", dependencies=[Depends(require_admin)])
def admin_summary() -> dict:
    level2 = _level2_rows()
    headline = []
    for exercise in ("lat_pulldown", "barbell_biceps_curl"):
        rows = level2.get(exercise, {})
        detected = _count(rows, "TP_rate_of_faults")
        false_alarms = _count(rows, "FP_rate_of_heldout_good")
        headline.append(
            {
                "exercise": exercise,
                "name": config.public_title(exercise),
                "detected": detected[0] if detected else None,
                "faults": detected[1] if detected else None,
                "falseAlarms": false_alarms[0] if false_alarms else None,
                "clean": false_alarms[1] if false_alarms else None,
            }
        )

    counts_only = []
    for exercise in ("deadlift", "pull_up"):
        rows = level2.get(exercise, {})
        values = {}
        for metric in ("TP_count", "FN_count", "FP_count", "TN_count"):
            row = rows.get(metric)
            values[metric.split("_")[0].lower()] = int(float(row.get("count") or 0)) if row else None
        counts_only.append(
            {"exercise": exercise, "name": config.public_title(exercise), **values}
        )

    overview = rating.overview()
    integrity = rating.compute_integrity()
    sessions = list_jobs()
    by_exercise: dict[str, int] = {}
    for payload in sessions:
        if payload.get("status") == "succeeded":
            key = str(payload.get("exercise") or "")
            by_exercise[key] = by_exercise.get(key, 0) + 1

    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "mode": config.MODE,
        "validated": headline,
        "countsOnly": counts_only,
        "review": overview.model_dump(),
        "integrity": {
            "generatedAt": integrity["generated_at"],
            "failed": integrity["failed"],
            "items": [row for row in integrity["items"] if row["verdict"] == "fail"],
        },
        "sessions": {
            "total": len(sessions),
            "succeeded": sum(1 for item in sessions if item.get("status") == "succeeded"),
            "byExercise": by_exercise,
        },
        "notes": [
            "Rates are shown as counts next to every rate. No percentage is printed for deadlift or pull up.",
            "Reviewer answers are stored server-side and exported as CSV.",
            "Excluded review items are withheld, not shown with a warning.",
        ],
    }


@app.post(
    "/api/admin/integrity/refresh",
    dependencies=[Depends(require_admin)],
)
def refresh_integrity() -> dict:
    payload = rating.write_integrity_report()
    return {
        "generatedAt": payload["generated_at"],
        "failed": payload["failed"],
        "items": len(payload["items"]),
    }


# ------------------------------------------------------- local HTTPS helper


def _ca_cert_path() -> Path:
    return config.REPO_ROOT / "certs" / "forma-ca.pem"


@app.get("/local-ca.crt", include_in_schema=False)
@app.get("/local-ca.pem", include_in_schema=False)
def local_ca_cert() -> Response:
    """Serve the public local CA so a phone can install and trust it.

    Only the public certificate is exposed; the CA private key stays in
    ``certs/forma-ca-key.pem`` and is never served.
    """
    path = _ca_cert_path()
    if not path.is_file():
        raise HTTPException(
            status_code=404,
            detail="No local certificate yet. Start the phone mode once.",
        )
    return Response(
        content=path.read_bytes(),
        media_type="application/x-x509-ca-cert",
        headers={"Content-Disposition": 'inline; filename="forma-ca.crt"'},
    )


# ----------------------------------------------------------- built front end


class _SpaStaticFiles(StaticFiles):
    """Serve the built SPA, falling back to index.html for client-side routes.

    A React route such as /review or /admin/reviewer exists only in the router,
    not on disk. Without this fallback a deep link would 404 in production. API
    paths and anything that looks like a real asset keep their 404 so a missing
    file is never silently replaced with HTML.
    """

    async def get_response(self, path: str, scope):  # type: ignore[override]
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            last = path.rsplit("/", 1)[-1]
            if exc.status_code != 404 or path.startswith("api") or "." in last:
                raise
            return await super().get_response("index.html", scope)


_DIST = config.WEBAPP_DIR / "frontend" / "dist"
if _DIST.is_dir():
    app.mount("/", _SpaStaticFiles(directory=str(_DIST), html=True), name="frontend")
