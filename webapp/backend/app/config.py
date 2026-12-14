"""Runtime configuration.

Every path and switch is an environment variable so the same service can run on
a laptop in replay mode and on the GPU host in real mode without code edits.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# webapp/backend/app/config.py -> webapp/backend -> webapp -> repository root
APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
WEBAPP_DIR = BACKEND_DIR.parent
REPO_ROOT = WEBAPP_DIR.parent

CODE_DIR = REPO_ROOT / "code"
DATA_DIR = BACKEND_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
JOBS_DIR = DATA_DIR / "jobs"
JOBS_SESSION_DIR = DATA_DIR / "session_outputs"
LOG_DIR = DATA_DIR / "logs"

WORK_DIR = REPO_ROOT / "work"
LIVE_SESSIONS_DIR = WORK_DIR / "live_sessions"
EVAL_DIR = WORK_DIR / "eval_metrics"

RATING_DIR = Path(
    os.environ.get("AGON_RATING_DIR", str(WORK_DIR / "rating_round_validated"))
)

# The original recordings are large and may not travel with the app. When the
# recordings root is absent, the "scored source exists" check becomes
# informational; the path-based checks (a good-heldout item inside the
# incorrect folder, and the filename tail) still run. Override with
# AGON_REQUIRE_SOURCE_FILES=1 or 0.
_SOURCE_RECORDINGS = REPO_ROOT / "data" / "recorded"
REQUIRE_SOURCE_FILES = (
    os.environ.get(
        "AGON_REQUIRE_SOURCE_FILES",
        "1" if _SOURCE_RECORDINGS.is_dir() else "0",
    )
    .strip()
    .lower()
    in {"1", "true", "yes", "on"}
)
INTEGRITY_JSON = Path(
    os.environ.get(
        "AGON_INTEGRITY_JSON",
        str(EVAL_DIR / "rating_package_integrity.json"),
    )
)
ANSWERS_CSV = Path(
    os.environ.get("AGON_ANSWERS_CSV", str(EVAL_DIR / "web_review_answers.csv"))
)

# "replay" replays a recorded pipeline session so the interface can be reviewed
# without a GPU. "real" shells out to code/live_pipeline.py for the upload.
MODE = os.environ.get("AGON_MODE", "replay").strip().lower()
if MODE not in {"replay", "real"}:
    MODE = "replay"

PYTHON = os.environ.get("AGON_PYTHON", sys.executable)
LIVE_PIPELINE = Path(os.environ.get("AGON_LIVE_PIPELINE", str(CODE_DIR / "live_pipeline.py")))
GOOD_ROOT = Path(os.environ.get("AGON_GOOD_ROOT", str(REPO_ROOT)))
POSE_MODEL = os.environ.get("AGON_POSE_MODEL", "yolo11n-pose.pt")
DEVICE = os.environ.get("AGON_DEVICE", "").strip()
VLM = os.environ.get("AGON_VLM", "none").strip().lower()
VLM_ON = os.environ.get("AGON_VLM_ON", "flagged").strip().lower()

# Live camera over WebSocket. The browser sends JPEG frames; this process runs
# the pose model and the rep tracker. Each of these can be tuned per host.
LIVE_POSE_MODEL = os.environ.get("AGON_LIVE_POSE_MODEL", POSE_MODEL)
LIVE_DEVICE = os.environ.get("AGON_LIVE_DEVICE", DEVICE).strip()
LIVE_IMGSZ = int(os.environ.get("AGON_LIVE_IMGSZ", "640"))
LIVE_MAX_FPS = float(os.environ.get("AGON_LIVE_MAX_FPS", "12"))
# Per-rep form scoring uses the validated one-class detector. Set to 0 to count
# reps only. A missing detector never blocks the skeleton or the rep count.
LIVE_FORM_SCORING = os.environ.get("AGON_LIVE_FORM_SCORING", "1").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
LIVE_FORM_FPR = float(os.environ.get("AGON_LIVE_FORM_FPR", "0.05"))
LIVE_DETECTOR_DIR = Path(
    os.environ.get("AGON_LIVE_DETECTOR_DIR", str(WORK_DIR / "live_detectors"))
)
JOB_TIMEOUT_S = int(os.environ.get("AGON_JOB_TIMEOUT_S", "1800"))
REPLAY_DELAY_S = float(os.environ.get("AGON_REPLAY_DELAY_S", "4.0"))
REPLAY_SESSION = os.environ.get("AGON_REPLAY_SESSION", "").strip()

MAX_UPLOAD_BYTES = int(os.environ.get("AGON_MAX_UPLOAD_MB", "200")) * 1024 * 1024
ALLOWED_SUFFIXES = {".mp4", ".mov", ".webm", ".mkv", ".avi"}

# Optional shared secret for the evaluation/admin endpoints. When empty the
# endpoints are open, which is only acceptable on a local machine.
ADMIN_TOKEN = os.environ.get("AGON_ADMIN_TOKEN", "").strip()

CORS_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "AGON_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173",
    ).split(",")
    if origin.strip()
]

# Browser labels for the nine documented movements. The live service only
# accepts the movements that have a validated detector on disk; the rest are
# refused with an explicit message rather than guessed.
EXERCISE_TITLES = {
    "barbell_biceps_curl": "Barbell curl",
    "bench_press": "Bench press",
    "deadlift": "Deadlift",
    "hammer_curl": "Hammer curl",
    "lat_pulldown": "Lat pulldown",
    "pull_up": "Pull up",
    "push_up": "Push up",
    "shoulder_press": "Shoulder press",
    "squat": "Squat",
}

# The browser uses a shorter id for the curl than the pipeline folder name.
WEB_TO_PIPELINE = {
    "barbell_curl": "barbell_biceps_curl",
    "bench_press": "bench_press",
    "deadlift": "deadlift",
    "hammer_curl": "hammer_curl",
    "lat_pulldown": "lat_pulldown",
    "pull_up": "pull_up",
    "push_up": "push_up",
    "shoulder_press": "shoulder_press",
    "squat": "squat",
}

COUNTS_ONLY = {"deadlift", "pull_up"}


def ensure_dirs() -> None:
    for directory in (DATA_DIR, UPLOAD_DIR, JOBS_DIR, JOBS_SESSION_DIR, LOG_DIR, EVAL_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def public_title(pipeline_exercise: str) -> str:
    return EXERCISE_TITLES.get(pipeline_exercise, pipeline_exercise.replace("_", " ").title())


def detector_available(pipeline_exercise: str) -> bool:
    """True when work/form_model has a folder for this movement."""
    return (WORK_DIR / "form_model" / pipeline_exercise).is_dir()
