"""Read the pipeline's own session folder into the API shape.

The GPU service already writes ``reps.csv``, ``feedback.jsonl`` and
``summary.json``. This module is deliberately read-only: it never re-scores a
rep and never rewrites a session. If a value is missing it stays missing.
"""

from __future__ import annotations

import sys
import csv
import json
import math
import statistics
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from . import config
if "live_pipeline" not in sys.modules:
    from . import config
    code_dir = config.CODE_DIR
    if str(code_dir) not in sys.path:
        sys.path.insert(0, str(code_dir))
    from live_pipeline import warm_feedback
from .models import (
    CountsOut,
    FeedbackOut,
    MetricOut,
    RepOut,
    SessionOut,
)

METRICS: list[tuple[str, str, str]] = [
    ("rom_deg", "Range of motion", "deg"),
    ("peak_flexion_deg", "Deepest flexion", "deg"),
    ("peak_extension_deg", "Fullest extension", "deg"),
    ("trunk_lean_mean_deg", "Mean trunk lean", "deg"),
    ("trunk_lean_max_deg", "Maximum trunk lean", "deg"),
    ("trunk_lean_range_deg", "Trunk movement", "deg"),
    ("shoulder_swing_range_deg", "Shoulder swing", "deg"),
    ("duration_s", "Rep duration", "s"),
    ("tempo_ratio", "Lift/lower tempo ratio", ""),
    ("peak_velocity_dps", "Peak joint speed", "deg/s"),
    ("mean_kp_conf", "Mean keypoint confidence", ""),
    ("frontality", "Frontality", ""),
]

LIMITATIONS = [
    "Research prototype. Not medical advice.",
    "Measures 2D pose only. It cannot judge grip, fingers, palms or foot placement.",
    "Detection is validated for the headline movements; attribution of a fault to a "
    "specific joint or cue is not.",
    "A flagged rep means the form differed from the reference band. It is not a diagnosis.",
    "A not-scored rep has no verdict. Only the gate reason is shown.",
]

_PRIVACY_NOTE = {
    "masked": (
        "Faces are masked in the frames sent to the vision model and in the processed "
        "preview. The uploaded clip itself is kept unchanged."
    ),
    "overlay": "Skeleton overlay was used for model frames; the clip itself is unchanged.",
    "skeleton": "Only skeleton frames were sent to the vision model.",
    "raw": "Face masking was disabled for this session. The raw frames were used.",
}

_SOURCE_MAP = {
    "model": ("qwen_vision_model", "Qwen vision model"),
    "rules": ("rule_based_fallback", "Rule-based"),
    "skipped": ("rule_based_fallback", "Rule-based (model busy)"),
    "fallback": ("validator_fallback", "Validator fallback"),
    "gate": ("quality_gate", "Quality gate"),
    "error": ("error", "Feedback error"),
}


def _float(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null"}:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return None if math.isnan(number) else number


def _truth(value: Any) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes"}


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [row for row in csv.DictReader(handle) if (row.get("rep_no") or "").strip()]


def _read_feedback(path: Path) -> dict[int, dict[str, Any]]:
    latest: dict[int, dict[str, Any]] = {}
    if not path.exists():
        return latest
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        try:
            rep_no = int(record.get("rep_no"))
        except (TypeError, ValueError):
            continue
        previous = latest.get(rep_no)
        if previous is None or float(record.get("time") or 0) >= float(previous.get("time") or 0):
            latest[rep_no] = record
    return latest


def _valid_points(value: Any) -> bool:
    if not isinstance(value, list) or len(value) != 17:
        return False
    for point in value:
        if point is None:
            continue
        if not isinstance(point, list) or len(point) < 2:
            return False
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in point[:2]):
            return False
    return True


def _read_poses(session_dir: Path) -> dict[int, dict[str, Any]]:
    path = session_dir / "poses.json"
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    reps = payload.get("reps") if isinstance(payload, dict) else None
    if not isinstance(reps, dict):
        return {}
    out: dict[int, dict[str, Any]] = {}
    for key, value in reps.items():
        try:
            rep_no = int(key)
        except (TypeError, ValueError):
            continue
        if isinstance(value, dict):
            out[rep_no] = value
    return out


_REFERENCE_POSES_PATH = Path(__file__).resolve().parent / "reference_poses.json"


def _load_reference_poses() -> dict[str, Any]:
    try:
        payload = json.loads(_REFERENCE_POSES_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


_REFERENCE_POSES = _load_reference_poses()


def _reference_for(exercise: str, side: str | None) -> tuple[list[Any] | None, int | None]:
    """The validated correct-form pose drawn beside a rep, if one exists.

    Reference poses are real observations (the medoid of a group of correctly
    performed reps), never an averaged or hand-drawn ideal.
    """
    entry = _REFERENCE_POSES.get(exercise)
    if not isinstance(entry, dict):
        return None, None
    views = entry.get("views")
    if not isinstance(views, dict) or not views:
        return None, None
    chosen = views.get(side) if side else None
    if not isinstance(chosen, dict):
        chosen = views.get(entry.get("default") or "")
    if not isinstance(chosen, dict):
        chosen = next(iter(views.values()))
    if not isinstance(chosen, dict):
        return None, None
    points = chosen.get("points")
    if not _valid_points(points):
        return None, None
    n = chosen.get("n")
    return points, (int(n) if isinstance(n, (int, float)) else None)


def reference_views(exercise: str) -> dict[str, Any] | None:
    """Validated correct-form poses for the live overlay, or ``None``.

    The live screen draws the same real medoid the result page compares
    against. A movement with no validated reference returns nothing, so the
    app can say so rather than drawing a hand-made ideal.
    """
    entry = _REFERENCE_POSES.get(exercise)
    if not isinstance(entry, dict):
        return None
    views = entry.get("views")
    if not isinstance(views, dict):
        return None
    out: dict[str, Any] = {}
    for side, view in views.items():
        if not isinstance(view, dict):
            continue
        points = view.get("points")
        if not _valid_points(points):
            continue
        n = view.get("n")
        out[str(side)] = {
            "points": points,
            "reps": int(n) if isinstance(n, (int, float)) else None,
        }
    if not out:
        return None
    default = entry.get("default")
    if default not in out:
        default = next(iter(out))
    return {"default": str(default), "views": out}


def _stamp_from_dir(path: Path) -> str:
    head = path.name.split("_", 2)
    if len(head) >= 2 and len(head[0]) == 8 and len(head[1]) == 6:
        try:
            return datetime.strptime(f"{head[0]}_{head[1]}", "%Y%m%d_%H%M%S").isoformat()
        except ValueError:
            pass
    try:
        return datetime.fromtimestamp(path.stat().st_mtime).isoformat()
    except OSError:
        return datetime.now().isoformat()


def _fps(rows: list[dict[str, str]], summary: dict[str, Any]) -> float:
    ratios: list[float] = []
    for row in rows:
        end_frame = _float(row.get("abs_end"))
        end_s = _float(row.get("t_end_s"))
        if end_frame and end_s and end_frame > 0 and end_s > 0:
            ratios.append(end_frame / end_s)
    if ratios:
        return statistics.median(ratios)
    fps = _float(summary.get("fps"))
    return fps if fps and fps > 0 else 30.0


def _flagged_features(row: dict[str, str]) -> list[str]:
    """The detector feature names behind a flag, e.g. ``rom_deg low (60%)``."""
    text = (row.get("reasons") or "").strip()
    if not text:
        return []
    out: list[str] = []
    for chunk in text.split(";"):
        name = chunk.strip().split(" ")[0].strip()
        if name and name not in out:
            out.append(name)
    return out


def _metrics(row: dict[str, str]) -> list[MetricOut]:
    out: list[MetricOut] = []
    for key, label, unit in METRICS:
        if key not in row:
            continue
        value = _float(row.get(key))
        if value is None:
            continue
        out.append(MetricOut(key=key, label=label, value=round(value, 2), unit=unit))
    return out


def _feedback_for(
    record: dict[str, Any] | None,
    *,
    gated: bool,
    gate_message: str,
) -> FeedbackOut | None:
    if gated:
        text = (record or {}).get("text") or gate_message
        if not text:
            return None
        return FeedbackOut(
            source="quality_gate",
            label="Quality gate",
            message=str(warm_feedback(text)),
            validator="not_run",
            latencyMs=_latency(record),
        )

    if record is None:
        return None

    source = _SOURCE_MAP.get(str(record.get("source") or "").lower())
    if source is None:
        return None
    feedback_source, label = source

    validator = "not_run"
    if feedback_source == "qwen_vision_model":
        attempts = record.get("attempt_log") or []
        if isinstance(attempts, list) and attempts:
            validator = "passed" if attempts[-1].get("ok") else "flagged"
        else:
            validator = "passed"
    elif feedback_source in {"validator_fallback", "error"}:
        validator = "flagged"

    return FeedbackOut(
        source=feedback_source,  # type: ignore[arg-type]
        label=label,
        message=str(warm_feedback(record.get("text") or "")),
        validator=validator,  # type: ignore[arg-type]
        latencyMs=_latency(record),
    )


def _latency(record: dict[str, Any] | None) -> int | None:
    if not record:
        return None
    delay = _float(record.get("delay_s"))
    if delay is not None:
        return max(0, int(round(delay * 1000)))
    seconds = _float(record.get("vlm_seconds"))
    if seconds is not None:
        return max(0, int(round(seconds * 1000)))
    return None


def parse_session_dir(
    session_dir: Path,
    *,
    mode: str,
    session_id: str | None = None,
    requested_exercise: str | None = None,
) -> SessionOut | None:
    """Return the API session for a pipeline output folder, or None."""
    summary_path = session_dir / "summary.json"
    if not summary_path.exists():
        return None

    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
    except ValueError:
        return None

    exercise = str(summary.get("exercise") or "").strip()
    if not exercise:
        return None

    rows = _read_csv(session_dir / "reps.csv")
    feedback = _read_feedback(session_dir / "feedback.jsonl")
    poses = _read_poses(session_dir)
    fps = _fps(rows, summary)

    counts = CountsOut()
    reps: list[RepOut] = []
    gate_messages: list[str] = []

    for row in rows:
        try:
            rep_no = int(str(row.get("rep_no")).strip())
        except (TypeError, ValueError):
            continue

        gate = (row.get("gate") or "").strip()
        flagged = _truth(row.get("flagged"))
        fb = feedback.get(rep_no)
        gated = bool(gate)
        if gated:
            status = "not_scored"
            gate_message = str(warm_feedback((fb or {}).get("text") or "")).strip()
            if gate_message:
                gate_messages.append(gate_message)
        elif flagged:
            status = "flagged"
        else:
            status = "matched"

        end_s = _float(row.get("t_end_s"))
        duration_s = _float(row.get("duration_s"))
        if end_s is None:
            end_frame = _float(row.get("abs_end")) or 0.0
            end_s = end_frame / fps if fps else 0.0
        if duration_s is None:
            start_frame = _float(row.get("abs_start")) or 0.0
            end_frame = _float(row.get("abs_end")) or 0.0
            duration_s = max(0.0, (end_frame - start_frame) / fps) if fps else 0.0

        end_ms = max(0, int(round(end_s * 1000)))
        start_ms = max(0, end_ms - int(round(duration_s * 1000)))

        pose = poses.get(rep_no) or {}
        side = str(pose.get("side") or row.get("side") or "").strip() or None
        keypoints = pose.get("points")
        if not _valid_points(keypoints):
            keypoints = None
        reference = None
        reference_reps = None
        if keypoints is not None:
            reference, reference_reps = _reference_for(exercise, side)

        if status == "matched":
            counts.matched += 1
        elif status == "flagged":
            counts.flagged += 1
        else:
            counts.notScored += 1
        counts.total += 1

        reps.append(
            RepOut(
                index=rep_no,
                startMs=start_ms,
                endMs=end_ms,
                status=status,  # type: ignore[arg-type]
                gateReason=(str((fb or {}).get("text") or "").strip() or None) if gated else None,
                feedback=_feedback_for(fb, gated=gated, gate_message=""),
                metrics=_metrics(row),
                flagged=None if gated else flagged,
                flaggedFeatures=_flagged_features(row) if status == "flagged" else [],
                side=side,
                keypoints=keypoints,
                reference=reference,
                referenceReps=reference_reps,
            )
        )

    if not reps:
        frames = _float(summary.get("frames")) or 0.0
        duration_ms = int(round(frames / fps * 1000)) if fps else 0
    else:
        duration_ms = max(rep.endMs for rep in reps)

    counts_only = exercise in config.COUNTS_ONLY
    summary_text = (
        f"{counts.total} reps: {counts.matched} matched reference, "
        f"{counts.flagged} flagged for review, {counts.notScored} not scored."
    )

    privacy = str(summary.get("privacy") or "raw").strip().lower()
    if privacy not in _PRIVACY_NOTE:
        privacy = "raw"

    detector = summary.get("detector") if isinstance(summary.get("detector"), dict) else {}
    timings = {
        key: summary.get(key)
        for key in ("wall_seconds", "processed_fps", "pose_ms", "feedback_delay_s", "vlm_call_seconds")
        if summary.get(key) is not None
    }

    replay_note = None
    if mode == "replay":
        replay_note = (
            "Replay of a recorded session produced by this pipeline. It is not an "
            "analysis of the clip you uploaded."
        )

    return SessionOut(
        id=session_id or session_dir.name,
        exercise=exercise,
        title=config.public_title(exercise),
        capturedAt=_stamp_from_dir(session_dir),
        durationMs=duration_ms,
        countsOnly=counts_only,
        counts=counts,
        summary=summary_text,
        reps=reps,
        provenance=(
            "Recorded GPU pipeline session, replayed by the review service."
            if mode == "replay"
            else "GPU worker: pose estimation, one-class form detector, validated feedback."
        ),
        privacy=privacy,  # type: ignore[arg-type]
        privacyNote=_PRIVACY_NOTE[privacy],
        mode=mode,  # type: ignore[arg-type]
        source=str(summary.get("source") or ""),
        limitations=LIMITATIONS,
        gateFailures=list(dict.fromkeys(gate_messages)),
        detector=detector,
        timings=timings,
        engine=(
            "YOLO pose + one-class form detector"
            if summary.get("detector")
            else "Pipeline session"
        ),
        replayNote=replay_note,
    )
