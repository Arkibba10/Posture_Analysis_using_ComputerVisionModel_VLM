"""Real-time pose and repetition tracking over a WebSocket.

The browser sends JPEG frames; this module runs the same YOLO pose estimator
and repetition detector the validated desktop pipeline uses (``code/
live_pipeline.py``) and returns COCO-17 keypoints plus rep updates. Nothing is
written to disk: live frames are processed in memory and dropped.

The heavy imports are lazy. A machine without the pose stack can still run the
review app in replay mode; only opening the live screen fails, with an explicit
message instead of a mock skeleton.
"""

from __future__ import annotations

import collections
import importlib
import math
import sys
import threading
import time
from pathlib import Path
from typing import Any, Optional

from . import config, session_io


class LiveUnavailable(RuntimeError):
    """The live service cannot run on this host, with a machine-readable code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


# --------------------------------------------------------------- imports


_PIPELINE: Any = None
_PIPELINE_ERROR: Optional[str] = None
_IMPORT_LOCK = threading.Lock()


def _patch_torchvision_metadata() -> None:
    """Work around environments where torchvision's dist metadata is missing.

    Ultralytics reads ``importlib.metadata.version("torchvision")`` at import
    time and crashes if the value is ``None``. The package itself imports fine,
    so fall back to its ``__version__``. On a normal install this is a no-op.
    """
    try:
        import importlib.metadata as metadata
    except Exception:  # pragma: no cover - Python always has it
        return
    if getattr(metadata, "_forma_patched", False):
        return
    original = metadata.version

    def version(name: str, *args: Any, **kwargs: Any) -> str:
        value = original(name, *args, **kwargs)
        if value is None and name == "torchvision":
            try:
                import torchvision  # type: ignore

                return str(torchvision.__version__)
            except Exception:
                return "0.0.0"
        return value

    metadata.version = version  # type: ignore[assignment]
    metadata._forma_patched = True  # type: ignore[attr-defined]


def _pipeline() -> Any:
    """Import the validated desktop pipeline once."""
    global _PIPELINE, _PIPELINE_ERROR
    if _PIPELINE is not None:
        return _PIPELINE
    with _IMPORT_LOCK:
        if _PIPELINE is not None:
            return _PIPELINE
        if _PIPELINE_ERROR is not None:
            raise LiveUnavailable("pipeline_unavailable", _PIPELINE_ERROR)
        try:
            _patch_torchvision_metadata()
            code_dir = str(config.CODE_DIR)
            if code_dir not in sys.path:
                sys.path.insert(0, code_dir)
            _PIPELINE = importlib.import_module("live_pipeline")
        except Exception as exc:  # pragma: no cover - depends on the host
            _PIPELINE_ERROR = (
                f"{type(exc).__name__}: {exc}. The live service needs the "
                "pipeline modules and their dependencies on the GPU host."
            )
            raise LiveUnavailable("pipeline_unavailable", _PIPELINE_ERROR) from exc
        return _PIPELINE


def _weights_path(name: str) -> str:
    """Resolve a bare weight name against code/ so the package stays relocatable."""
    path = Path(name)
    if path.is_absolute():
        return str(path)
    candidate = config.CODE_DIR / name
    if candidate.is_file():
        return str(candidate)
    return name


# --------------------------------------------------------------- pose model


class PoseService:
    """One process-wide pose model, loaded on first use and serialised by a lock."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._estimator: Any = None
        self._error: Optional[str] = None
        self._device = "unknown"

    @property
    def device(self) -> str:
        return self._device

    def ensure(self) -> None:
        with self._lock:
            self._load_locked()

    def _load_locked(self) -> None:
        if self._estimator is not None:
            return
        if self._error is not None:
            raise LiveUnavailable("pose_unavailable", self._error)
        try:
            pipeline = _pipeline()
            import numpy as np

            estimator = pipeline.PoseEstimator(
                _weights_path(config.LIVE_POSE_MODEL),
                config.LIVE_DEVICE or None,
                imgsz=config.LIVE_IMGSZ,
            )
            # One throwaway frame turns a slow first real frame into a visible
            # start-up delay rather than lag during the first repetition.
            estimator(np.zeros((320, 320, 3), dtype=np.uint8))
            self._estimator = estimator
            self._device = str(getattr(estimator, "device", "unknown"))
        except LiveUnavailable:
            raise
        except Exception as exc:  # pragma: no cover - depends on the host
            self._error = (
                f"{type(exc).__name__}: {exc}. Install ultralytics, torch and "
                "the pose weights on the GPU host, or run the app without the "
                "live camera."
            )
            raise LiveUnavailable("pose_unavailable", self._error) from exc

    def infer(self, frame: Any) -> Optional[list[float]]:
        with self._lock:
            self._load_locked()
            return self._estimator(frame)


POSE = PoseService()


# --------------------------------------------------------------- live session


def decode_jpeg(data: bytes) -> Any:
    try:
        import cv2  # type: ignore
        import numpy as np

        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    except Exception:
        return None
    if frame is None or frame.size == 0:
        return None
    return frame


def _clamp(value: float, low: float = -0.25, high: float = 1.25) -> float:
    return low if value < low else high if value > high else value


def _keypoints_payload(row: Optional[list[float]], shape: tuple[int, ...]) -> list[list[float]]:
    """Convert the pipeline's flat [det, x, y, c, ...] row to normalised points.

    Pure Python so the browser-visible contract can be tested without the pose
    stack installed. Coordinates are relative to the frame and clamped slightly
    outside the image, which keeps a limb from shooting off the canvas when a
    joint is just past the edge.
    """
    if row is None or len(row) < 1 + 17 * 3:
        return []

    height, width = int(shape[0]), int(shape[1])
    if width <= 0 or height <= 0:
        return []
    out: list[list[float]] = []
    for index in range(17):
        x, y, conf = row[1 + 3 * index : 4 + 3 * index]
        out.append(
            [
                round(_clamp(float(x) / width), 4),
                round(_clamp(float(y) / height), 4),
                round(float(conf), 3),
            ]
        )
    return out


# One always-on setup cue per movement, so there is exercise-specific guidance
# even before the athlete moves. These describe setup, not a measured fault.
_EXERCISE_SETUP_CUES = {
    "barbell_biceps_curl": "Keep your elbows tucked in and your chest tall.",
    "hammer_curl": "Keep your elbows still and your shoulders relaxed.",
    "lat_pulldown": "Keep your chest tall and your shoulders down away from your ears.",
    "pull_up": "Keep your shoulders down and drive your elbows toward your ribs.",
    "shoulder_press": "Keep your chest up and press straight over your shoulders.",
    "squat": "Chest up, hips back, and knees tracking over your toes.",
    "deadlift": "Chest up, back flat, and hinge from your hips.",
    "bench_press": "Keep your wrists stacked over your elbows and your shoulders set.",
    "push_up": "Keep your body in one straight line from shoulders to ankles.",
}


def _angle(a, b, c) -> Optional[float]:
    """Angle at ``b`` between ``a`` and ``c`` in degrees."""
    ax, ay = a[0] - b[0], a[1] - b[1]
    cx, cy = c[0] - b[0], c[1] - b[1]
    na = math.hypot(ax, ay)
    nc = math.hypot(cx, cy)
    if na < 1e-6 or nc < 1e-6:
        return None
    cosine = max(-1.0, min(1.0, (ax * cx + ay * cy) / (na * nc)))
    return math.degrees(math.acos(cosine))


def _stance_report(points: list[list[float]], exercise: str) -> dict:
    """Derive stance cues from the same keypoints the browser draws.

    Every cue is produced here, on the service, so the front end renders text
    rather than inventing it. Cues are guidance about framing and posture; they
    never claim a form verdict, which stays with the validated detector.
    """
    unknown = {
        "state": "unknown",
        "label": "Step into frame",
        "cues": [],
        "metrics": {},
    }
    if not points or len(points) < 17:
        return unknown

    def seen(index: int, minimum: float = 0.30) -> bool:
        return index < len(points) and float(points[index][2]) >= minimum

    def at(index: int) -> tuple[float, float]:
        return (float(points[index][0]), float(points[index][1]))

    core = [5, 6, 11, 12]  # shoulders and hips
    if sum(1 for index in core if seen(index)) < 3:
        return {
            "state": "unknown",
            "label": "Step into frame",
            "cues": [
                {
                    "id": "framing",
                    "text": "Step back so your whole body is in the frame.",
                    "tone": "info",
                }
            ],
            "metrics": {},
        }

    fixes: list[dict] = []
    metrics: dict[str, float] = {}
    shoulders = [index for index in (5, 6) if seen(index)]
    hips = [index for index in (11, 12) if seen(index)] or shoulders

    if hips:
        centre_x = sum(at(index)[0] for index in hips) / len(hips)
        metrics["centreX"] = round(centre_x, 3)
        if centre_x < 0.40 or centre_x > 0.60:
            fixes.append(
                {
                    "id": "centre",
                    "text": "Move a little toward the middle of the frame.",
                    "tone": "fix",
                }
            )

    if len(shoulders) == 2:
        width = abs(at(5)[0] - at(6)[0])
        metrics["shoulderWidth"] = round(width, 3)
        if width < 0.16:
            fixes.append(
                {
                    "id": "distance_far",
                    "text": "Please step a little closer so you fill more of the frame.",
                    "tone": "fix",
                }
            )
        elif width > 0.55:
            fixes.append(
                {
                    "id": "distance_close",
                    "text": "Please take a small step back so your arms stay in view.",
                    "tone": "fix",
                }
            )

        tilt = abs(at(5)[1] - at(6)[1])
        metrics["shoulderTilt"] = round(tilt, 3)
        if tilt > 0.05:
            lower = "left" if at(5)[1] > at(6)[1] else "right"
            fixes.append(
                {
                    "id": "shoulder_tilt",
                    "text": f"Please lift your {lower} shoulder a little so they're level.",
                    "tone": "fix",
                }
            )

    if shoulders and hips:
        sx = sum(at(index)[0] for index in shoulders) / len(shoulders)
        sy = sum(at(index)[1] for index in shoulders) / len(shoulders)
        hx = sum(at(index)[0] for index in hips) / len(hips)
        hy = sum(at(index)[1] for index in hips) / len(hips)
        vertical = max(1e-4, abs(hy - sy))
        lean = math.degrees(math.atan2(abs(sx - hx), vertical))
        metrics["torsoLean"] = round(lean, 1)
        if lean > 16.0:
            fixes.append(
                {
                    "id": "torso",
                    "text": "Bring your chest up and stack your shoulders over your hips.",
                    "tone": "fix",
                }
            )

    # Movement-specific alignment checks, only when the relevant joints are
    # clearly visible. A missing joint never produces a cue.
    if exercise in ("barbell_biceps_curl", "hammer_curl") and all(
        seen(index) for index in (5, 6, 7, 8)
    ):
        flare = (abs(at(7)[0] - at(5)[0]) + abs(at(8)[0] - at(6)[0])) / 2.0
        metrics["elbowFlare"] = round(flare, 3)
        if flare > 0.13:
            fixes.append(
                {
                    "id": "elbows",
                    "text": "Please bring your elbows in closer to your ribs.",
                    "tone": "fix",
                }
            )

    if exercise == "push_up":
        for shoulder, hip, ankle in ((5, 11, 15), (6, 12, 16)):
            if all(seen(index) for index in (shoulder, hip, ankle)):
                body = _angle(at(shoulder), at(hip), at(ankle))
                if body is not None:
                    metrics["bodyLine"] = round(body, 1)
                    if body < 158.0:
                        fixes.append(
                            {
                                "id": "body_line",
                                "text": "Please lift your hips so your body stays in one line.",
                                "tone": "fix",
                            }
                        )
                    break

    cues = fixes[:3]
    setup = _EXERCISE_SETUP_CUES.get(exercise)
    if setup:
        cues.append({"id": "setup", "text": setup, "tone": "info"})
    if not fixes:
        cues.insert(
            0,
            {
                "id": "framed",
                "text": "You're well framed and looking strong. Keep it up.",
                "tone": "good",
            },
        )

    state = "adjust" if fixes else "ok"
    label = "Adjust your stance" if fixes else "Stance looks good"
    return {"state": state, "label": label, "cues": cues, "metrics": metrics}


class LiveSession:
    """Per-connection state: frame counter, rep tracker and optional form model."""

    def __init__(self, exercise: str) -> None:
        self.pipeline = _pipeline()
        self.exercise = exercise
        self.tracker = self.pipeline.RepTracker(
            exercise,
            fixed_fps=None,
            check_every=3,
            settle_s=0.55,
        )
        self.detector = None
        self.form_note = "disabled"
        self._load_detector()

        # Fail before the client starts streaming if the pose model is missing.
        POSE.ensure()
        self.device = POSE.device

        self.started = time.monotonic()
        self.index = 0
        self.frames = 0
        self.stats: collections.Counter = collections.Counter()
        self.last_rep: Optional[dict] = None
        self.last_angle: Optional[float] = None
        self.last_pose_ms = 0.0
        self._times: collections.deque = collections.deque(maxlen=40)
        # Cues are held briefly so a joint wobbling in and out of view does not
        # make the on-screen text flicker. Keyed by cue id.
        self._cue_seen: dict[str, tuple[float, dict]] = {}
        self._cue_hold_s = 1.2

    # -- form model ---------------------------------------------------------

    def _load_detector(self) -> None:
        if not config.LIVE_FORM_SCORING:
            self.form_note = "disabled by AGON_LIVE_FORM_SCORING=0"
            return
        cache = config.LIVE_DETECTOR_DIR / (
            f"{self.exercise}_fpr{config.LIVE_FORM_FPR:g}.joblib"
        )
        try:
            self.detector = self.pipeline.FormDetector.build(
                config.GOOD_ROOT,
                self.exercise,
                config.LIVE_FORM_FPR,
                cache,
            )
            payload = getattr(self.detector, "p", {}) or {}
            self.form_note = (
                f"loaded ({payload.get('n_reps', '?')} correct-form reps from "
                f"{payload.get('n_videos', '?')} videos)"
            )
        except Exception as exc:
            # Rep counting still works without the one-class detector. Say so
            # rather than inventing a verdict.
            self.form_note = f"unavailable ({type(exc).__name__}: {exc})"

    # -- protocol -----------------------------------------------------------

    def ready_payload(self) -> dict:
        return {
            "type": "ready",
            "exercise": self.exercise,
            "title": config.public_title(self.exercise),
            "device": self.device,
            "poseModel": config.LIVE_POSE_MODEL,
            "formScoring": self.detector is not None,
            "formNote": self.form_note,
            "privacy": (
                "Frames are analysed in memory by the pose service and are not "
                "written to disk in this build."
            ),
            "coaching": (
                "Live stance cues are computed by the pose service from the same "
                "keypoints. They are guidance, not a form verdict."
            ),
            "reference": session_io.reference_views(self.exercise),
            "maxFps": config.LIVE_MAX_FPS,
        }

    def process(self, frame: Any, timestamp: Optional[float] = None) -> dict:
        # A supplied timestamp lets a recorded clip be replayed through exactly
        # the same path in tests; live calls use the wall clock.
        t = time.monotonic() - self.started if timestamp is None else float(timestamp)
        t0 = time.perf_counter()
        row = POSE.infer(frame)
        self.last_pose_ms = (time.perf_counter() - t0) * 1000.0

        self.tracker.push(self.index, t, row)
        self.index += 1
        self.frames += 1
        self._times.append(t)

        new_reps: list[dict] = []
        for rep in self.tracker.poll():
            info = self._rep_info(rep)
            new_reps.append(info)
            self.last_rep = info

        if self.tracker.last_angle is not None:
            self.last_angle = float(self.tracker.last_angle)

        points = _keypoints_payload(row, frame.shape)
        stance = _stance_report(points, self.exercise)
        cues = self._stabilise_cues(stance.get("cues", []), t)
        has_fix = any(cue.get("tone") == "fix" for cue in cues)
        if stance["state"] == "unknown":
            stance_state = "unknown"
        else:
            stance_state = "adjust" if has_fix else "ok"

        return {
            "type": "frame",
            "n": self.index,
            "t": round(t, 3),
            "keypoints": points,
            "detected": bool(row),
            "reps": int(self.stats["reps"]),
            "flagged": int(self.stats["flagged"]),
            "unscored": int(self.stats["unscored"]),
            "angle": round(self.last_angle, 1) if self.last_angle is not None else None,
            "poseMs": round(self.last_pose_ms, 1),
            "fps": round(self._fps(), 1),
            "newReps": new_reps,
            "lastRep": self.last_rep,
            "cues": cues,
            "stance": {
                "state": stance_state,
                "label": (
                    "Step into frame"
                    if stance_state == "unknown"
                    else "Adjust your stance"
                    if stance_state == "adjust"
                    else "Stance looks good"
                ),
                "metrics": stance.get("metrics", {}),
            },
        }

    def _stabilise_cues(self, cues: list[dict], now: float) -> list[dict]:
        """Hold each cue for a short window so the text does not flicker."""
        for cue in cues:
            self._cue_seen[str(cue.get("id"))] = (now, cue)
        order = {str(cue.get("id")): rank for rank, cue in enumerate(cues)}
        keep: list[tuple[float, dict]] = []
        for cue_id, (seen, cue) in list(self._cue_seen.items()):
            if now - seen <= self._cue_hold_s:
                keep.append((seen, cue))
            else:
                del self._cue_seen[cue_id]
        keep.sort(key=lambda item: (order.get(str(item[1].get("id")), 99), -item[0]))
        return [cue for _, cue in keep]

    def flush(self) -> list[dict]:
        """Emit the final rep once the stream has settled or the user stops."""
        out: list[dict] = []
        for rep in self.tracker.poll(force=True):
            info = self._rep_info(rep)
            out.append(info)
            self.last_rep = info
        return out

    def _fps(self) -> float:
        if len(self._times) < 2:
            return 0.0
        span = self._times[-1] - self._times[0]
        if span <= 0:
            return 0.0
        return (len(self._times) - 1) / span

    # -- rep verdict ---------------------------------------------------------

    def _rep_info(self, rep: Any) -> dict:
        metrics = rep.metrics or {}
        self.stats["reps"] += 1
        info: dict = {
            "n": int(rep.rep_no),
            "side": metrics.get("side"),
            "durationS": round(float(metrics.get("duration_s") or 0.0), 2),
            "source": "counted",
            "verdict": "counted",
            "text": "",
        }
        if self.detector is None:
            return info

        gate = self.pipeline.gate_reason(metrics, self.detector.features)
        if gate:
            self.stats["unscored"] += 1
            info.update(
                verdict="unscored",
                source="gate",
                gate=gate[0],
                text=gate[1],
            )
            return info

        verdict = self.detector.score(metrics)
        flagged = bool(verdict["flagged"])
        self.stats["flagged" if flagged else "good"] += 1
        info.update(
            verdict="flagged" if flagged else "good",
            source="rules",
            score=verdict["score"],
            threshold=verdict["threshold"],
            text=self.pipeline.rule_feedback(verdict, int(rep.rep_no)),
            reasons=verdict["reasons"],
        )
        return info

    def summary(self) -> dict:
        return {
            "type": "end",
            "exercise": self.exercise,
            "frames": self.frames,
            "seconds": round(time.monotonic() - self.started, 1),
            "reps": int(self.stats["reps"]),
            "flagged": int(self.stats["flagged"]),
            "unscored": int(self.stats["unscored"]),
            "formScoring": self.detector is not None,
        }


def create_session(exercise: str) -> LiveSession:
    """Build a session, raising LiveUnavailable with a readable reason."""
    if exercise not in config.WEB_TO_PIPELINE.values():
        raise LiveUnavailable("unsupported_exercise", f"Unsupported movement: {exercise}")
    return LiveSession(exercise)
