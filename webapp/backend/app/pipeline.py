"""Background job runner for uploaded clips.

Real mode shells out to ``code/live_pipeline.py``. Replay mode parses a recorded
session folder (``work/live_sessions``) so the browser flow can be reviewed
without a GPU. A replay job is always labelled as such in the API response.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import config
from .models import JobOut, SessionOut
from .session_io import parse_session_dir
from .store import append_log, list_jobs, load_job, save_job


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id() -> str:
    return f"ses_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"


def pipeline_exercise(web_exercise: str) -> str:
    return config.WEB_TO_PIPELINE.get(web_exercise, web_exercise)


def supported_in_real_mode(web_exercise: str) -> bool:
    return config.detector_available(pipeline_exercise(web_exercise))


def _job_payload(
    job_id: str,
    *,
    mode: str,
    exercise: str,
    requested: str,
    title: str,
    face_mask: bool,
) -> dict:
    stamp = _now()
    return {
        "id": job_id,
        "status": "queued",
        "stage": "queued",
        "progress": 0.0,
        "message": "Waiting for a worker.",
        "error": None,
        "createdAt": stamp,
        "updatedAt": stamp,
        "mode": mode,
        "exercise": exercise,
        "requestedExercise": requested,
        "title": title,
        "faceMask": face_mask,
        "session": None,
        "log": [],
    }


def _update(job_id: str, **changes) -> None:
    payload = load_job(job_id)
    if payload is None:
        return
    payload.update(changes)
    payload["updatedAt"] = _now()
    save_job(payload)


def recover_interrupted_jobs() -> None:
    """Mark jobs whose worker died with the process as failed, not running forever.

    Workers run in-process threads, so a service restart cannot resume them.
    Saying so is honest; leaving a spinner that will never move is not.

    Replay mode is used by the test suite, which must never touch real jobs in
    the shared store, so recovery only runs on a real GPU host.
    """
    if config.MODE != "real":
        return
    for payload in list_jobs():
        if payload.get("status") not in {"queued", "running"}:
            continue
        _update(
            payload["id"],
            status="failed",
            stage="failed",
            progress=1.0,
            message="The review service restarted before this job finished.",
            error="The worker was interrupted. Upload the clip again to analyse it.",
        )


def _recorded_sessions() -> list[Path]:
    if not config.LIVE_SESSIONS_DIR.is_dir():
        return []
    dirs = [
        path
        for path in config.LIVE_SESSIONS_DIR.iterdir()
        if path.is_dir() and (path / "summary.json").exists()
    ]
    dirs.sort(key=lambda path: (path / "summary.json").stat().st_mtime, reverse=True)
    return dirs


def _recorded_exercises(sessions: list[Path]) -> list[str]:
    """The exercise each recorded session actually contains, in folder order."""
    names: list[str] = []
    for path in sessions:
        exercise = ""
        try:
            data = json.loads((path / "summary.json").read_text(encoding="utf-8"))
            exercise = str(data.get("exercise") or "")
        except (OSError, ValueError):
            exercise = ""
        if not exercise:
            parts = path.name.split("_")
            exercise = "_".join(parts[2:]) if len(parts) > 2 else path.name
        if exercise and exercise not in names:
            names.append(exercise)
    return names


def _pick_replay_session(exercise: str) -> Path | None:
    sessions = _recorded_sessions()
    if not sessions:
        return None
    if config.REPLAY_SESSION:
        wanted = Path(config.REPLAY_SESSION)
        for path in sessions:
            if path.name == config.REPLAY_SESSION or str(path) == str(wanted):
                return path
        if wanted.is_dir() and (wanted / "summary.json").exists():
            return wanted
    if exercise:
        for path in sessions:
            if exercise in path.name:
                return path
    # No honest match. Returning a different movement's recording would make
    # the app look like it analysed this upload, so refuse instead.
    return None


def _session_preview(session_dir: Path) -> Path | None:
    """Return a browser-playable preview of the analysed frames.

    The worker records ``annotated.mp4`` with the face masked and the skeleton
    drawn. OpenCV's MP4 writer uses MPEG-4 Part 2, which browsers often refuse,
    so it is transcoded to H.264 when ffmpeg is available. If transcoding is not
    possible the recorded file is left as-is; if no recording exists the result
    page falls back to the uploaded clip.
    """
    annotated = session_dir / "annotated.mp4"
    if not annotated.is_file() or annotated.stat().st_size == 0:
        return None
    preview = session_dir / "preview.mp4"
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        try:
            done = subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    str(annotated),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "23",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(preview),
                ],
                capture_output=True,
                timeout=900,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            done = None
        if (
            done is not None
            and done.returncode == 0
            and preview.is_file()
            and preview.stat().st_size > 0
        ):
            annotated.unlink(missing_ok=True)
            return preview.resolve()
    return annotated.resolve()


def _replay(job_id: str, exercise: str) -> None:
    session_dir = _pick_replay_session(exercise)
    if session_dir is None:
        available = _recorded_exercises(_recorded_sessions())
        readable = ", ".join(available) if available else "none"
        _update(
            job_id,
            status="failed",
            stage="failed",
            progress=1.0,
            message=(
                f"No recorded {config.public_title(exercise)} session is "
                "available to replay."
            ),
            error=(
                "Replay mode only has recordings for: "
                f"{readable}. It will not replay a different movement as if it "
                "were this upload. Run the app in real mode on the GPU host to "
                "analyse this clip, or upload one of the recorded movements."
            ),
        )
        return

    stages = [
        ("upload", 0.10, "Upload received by the review service."),
        ("decode", 0.25, "Reading video metadata and key frames."),
        ("pose", 0.45, "Pose estimation on the GPU worker."),
        ("score", 0.70, "Scoring reps against the good-form reference."),
        ("validate", 0.88, "Checking feedback against the measurements."),
    ]
    _update(job_id, status="running", stage="upload", progress=0.05, message="Job started.")
    step = config.REPLAY_DELAY_S / max(1, len(stages))
    for stage, progress, message in stages:
        append_log(job_id, message)
        _update(job_id, stage=stage, progress=progress, message=message)
        time.sleep(max(0.0, step))

    session: SessionOut | None = parse_session_dir(
        session_dir, mode="replay", session_id=job_id, requested_exercise=exercise
    )
    if session is None:
        _update(
            job_id,
            status="failed",
            stage="failed",
            progress=1.0,
            message="The recorded session could not be read.",
            error=f"Could not parse {session_dir}.",
        )
        return

    _update(
        job_id,
        status="succeeded",
        stage="done",
        progress=1.0,
        message=(
            f"Replayed {session_dir.name}. This is a recorded session, "
            "not an analysis of the uploaded clip."
        ),
        session=session.model_dump(),
    )


def _real(job_id: str, exercise: str, upload_path: Path, face_mask: bool) -> None:
    if not config.LIVE_PIPELINE.exists():
        _update(
            job_id,
            status="failed",
            stage="failed",
            progress=1.0,
            message="The GPU pipeline is not installed on this host.",
            error=f"Missing {config.LIVE_PIPELINE}.",
        )
        return
    if not supported_in_real_mode(exercise):
        _update(
            job_id,
            status="failed",
            stage="failed",
            progress=1.0,
            message="No validated detector is available for this movement on this host.",
            error=(
                f"{config.WORK_DIR / 'form_model' / pipeline_exercise(exercise)} "
                "does not exist. The service refuses to guess."
            ),
        )
        return

    out_dir = config.JOBS_SESSION_DIR / job_id
    out_dir.mkdir(parents=True, exist_ok=True)
    command = [
        config.PYTHON,
        str(config.LIVE_PIPELINE),
        "--source",
        str(upload_path),
        "--exercise",
        pipeline_exercise(exercise),
        "--good-root",
        str(config.GOOD_ROOT),
        "--pose-model",
        config.POSE_MODEL,
        "--vlm",
        config.VLM,
        "--vlm-on",
        config.VLM_ON,
        "--privacy",
        "masked" if face_mask else "raw",
        "--record",
        "--no-display",
        "--out",
        str(out_dir),
    ]
    if config.DEVICE:
        command.extend(["--device", config.DEVICE])

    _update(
        job_id,
        status="running",
        stage="start",
        progress=0.03,
        message="Starting the GPU worker.",
    )
    append_log(job_id, " ".join(command))
    started = time.monotonic()
    try:
        proc = subprocess.Popen(
            command,
            cwd=str(config.CODE_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env={
                **__import__("os").environ,
                "PYTHONUNBUFFERED": "1",
                # transformers 5.x tries to download CUDA hub kernels unless
                # this is off; those kernels need Triton, which Windows lacks.
                "USE_HUB_KERNELS": __import__("os").environ.get("USE_HUB_KERNELS", "0"),
            },
        )
    except OSError as exc:
        _update(
            job_id,
            status="failed",
            stage="failed",
            progress=1.0,
            message="The GPU worker could not be started.",
            error=str(exc),
        )
        return

    assert proc.stdout is not None
    progress = 0.05
    for line in proc.stdout:
        append_log(job_id, line)
        text = line.strip()
        if not text:
            continue
        if text.startswith("[session]"):
            progress = max(progress, 0.18)
        elif text.startswith("[pose]"):
            progress = max(progress, 0.28)
        elif text.startswith("[detector]"):
            progress = max(progress, 0.35)
        elif " reps " in text:
            progress = max(progress, 0.65)
        _update(
            job_id,
            stage="worker",
            progress=min(progress, 0.9),
            message=text[:280],
        )
        if time.monotonic() - started > config.JOB_TIMEOUT_S:
            proc.kill()
            _update(
                job_id,
                status="failed",
                stage="failed",
                progress=1.0,
                message="The GPU worker timed out.",
                error=f"Exceeded {config.JOB_TIMEOUT_S} seconds.",
            )
            return

    return_code = proc.wait()
    if return_code != 0:
        _update(
            job_id,
            status="failed",
            stage="failed",
            progress=1.0,
            message="The GPU worker stopped with an error.",
            error=f"live_pipeline.py exited with code {return_code}.",
        )
        return

    summaries = sorted(out_dir.glob("*/summary.json"), key=lambda path: path.stat().st_mtime)
    if not summaries:
        _update(
            job_id,
            status="failed",
            stage="failed",
            progress=1.0,
            message="The worker finished without a session summary.",
            error=f"No summary.json under {out_dir}.",
        )
        return

    session = parse_session_dir(
        summaries[-1].parent, mode="real", session_id=job_id, requested_exercise=exercise
    )
    if session is None:
        _update(
            job_id,
            status="failed",
            stage="failed",
            progress=1.0,
            message="The session summary could not be read.",
            error=str(summaries[-1]),
        )
        return

    _update(
        job_id,
        stage="preview",
        progress=0.95,
        message="Rendering the processed preview with the skeleton drawn.",
    )
    preview = _session_preview(summaries[-1].parent)
    if preview is not None:
        append_log(job_id, f"Processed preview: {preview.name}")

    _update(
        job_id,
        status="succeeded",
        stage="done",
        progress=1.0,
        message=session.summary,
        session=session.model_dump(),
        processedPath=str(preview) if preview is not None else None,
    )


def start_job(
    *, web_exercise: str, upload_path: Path, face_mask: bool, mode: str | None = None
) -> JobOut:
    mode = (mode or config.MODE).lower()
    exercise = pipeline_exercise(web_exercise)
    job_id = _new_id()
    payload = _job_payload(
        job_id,
        mode=mode,
        exercise=exercise,
        requested=web_exercise,
        title=config.public_title(exercise),
        face_mask=face_mask,
    )
    # Keep the upload path on the job. The result page uses it to show the clip
    # that was analysed, and a restart can tell what was interrupted.
    payload["sourcePath"] = str(upload_path)
    save_job(payload)

    # Replay mode never reads the upload. Delete it immediately so a demo run
    # does not quietly accumulate clips that were never going to be analysed.
    if mode == "replay":
        upload_path.unlink(missing_ok=True)

    target = _replay if mode == "replay" else _real
    args = (
        (job_id, exercise)
        if mode == "replay"
        else (job_id, exercise, upload_path, face_mask)
    )
    threading.Thread(target=target, args=args, daemon=True).start()
    return JobOut(**payload)
