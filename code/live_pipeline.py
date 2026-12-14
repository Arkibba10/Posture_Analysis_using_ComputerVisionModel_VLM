"""
live_pipeline.py
The arrows: run the whole system end to end on live or recorded footage.

    video feed -> pose estimation -> biomechanical analysis
        -> trigger (rep complete / fault detected)
        -> vision-language reasoning -> validated feedback -> screen

Every stage reuses the code the thesis already validated. Nothing here
re-implements the measurement: angles, repetition segmentation and per-rep
metrics come from stage2_angles_reps, the form model is the one-class
Mahalanobis detector from train_form_oneclass, the language model runner and
prompt come from stage5_vlm_benchmark, and every reply passes through
validator.py before anyone sees it. What this file adds is the plumbing:
a live frame loop, online repetition detection, the trigger, a background
coach so the camera never waits on the language model, privacy masking, and
session logging.

Sources
-------
  --source 0                          a webcam
  --source path\\to\\clip.mp4          a recorded video
  --source http://192.168.0.5:8080/video
                                      a phone camera streamed over Wi-Fi, for
                                      example with the Android "IP Webcam"
                                      app. This is the bridge to the phone
                                      until the mobile app exists.

Trigger
-------
Every completed repetition is scored by the form model in milliseconds.
  --vlm-on flagged   (default) only flagged repetitions go to the language
                     model; correct ones get instant feedback with no model
                     call. Cheapest, and the most private: a correct rep never
                     sends an image anywhere.
  --vlm-on every-rep every completed repetition goes to the language model,
                     exactly as drawn in the architecture diagram.

If the language model is still busy when a new flagged rep arrives, the
newest rep replaces any rep still waiting, and the skipped one receives the
rule-based feedback instead. The athlete always hears about the latest rep.

Privacy
-------
  --privacy masked   (default) face pixelated, skeleton drawn on top
  --privacy overlay  full frame plus skeleton
  --privacy skeleton skeleton on black, no image content at all
  --privacy raw      the untouched frame
The model runs locally either way; nothing leaves the machine.

Usage
-----
  python live_pipeline.py --source 0 --exercise "barbell biceps curl" ^
      --good-root E:\\G12\\G12\\good_run

  python live_pipeline.py --source clip.mp4 --exercise lat_pulldown ^
      --good-root E:\\G12\\G12\\good_run --vlm none --no-display

Keys while the window is open: q quits, space pauses.

Everything a session produces lands in
  <good-root>/work/live_sessions/<timestamp>_<exercise>/
    reps.csv        one row per repetition, written as it happens
    feedback.jsonl  every piece of feedback, with its source and delay
    vlm_frames/     the exact (privacy-processed) images the model saw
    summary.json    counts and timings for the whole session
    annotated.mp4   only with --record
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import os
import queue
import re
import sys
import textwrap
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import thesis_common as tc  # noqa: E402
from stage2_angles_reps import (  # noqa: E402
    compute_signals, config_for, detect_reps, rep_metrics,
)

# --------------------------------------------------------------------------
# Constants shared with training. These must match train_form_oneclass and
# stage 3, or a live repetition is judged by a different rule than the
# reference repetitions were filtered by.
# --------------------------------------------------------------------------

GATE_MIN_CONF = 0.55
GATE_FRONT = (0.30, 1.40)
GATE_DURATION = (0.4, 12.0)
GATE_MIN_ROM = 20.0
GATE_MIN_VALID = 0.6

# Context lines the VLM sees. Labels must match the phrases validator.py
# parses, or its contradiction check cannot find them.
CONTEXT_METRICS = [
    ("rom_deg", "Range of motion", "deg"),
    ("peak_flexion_deg", "Deepest flexion", "deg"),
    ("peak_extension_deg", "Fullest extension", "deg"),
    ("trunk_lean_mean_deg", "Mean trunk lean from vertical", "deg"),
    ("trunk_lean_max_deg", "Maximum trunk lean", "deg"),
    ("shoulder_swing_range_deg", "Shoulder swing", "deg"),
    ("trunk_lean_range_deg", "Trunk movement during the rep", "deg"),
    ("duration_s", "Repetition duration", "s"),
    ("tempo_ratio", "Lift to lower tempo ratio", ""),
    ("peak_velocity_dps", "Peak joint speed", "deg/s"),
]
LABEL = {k: lbl for k, lbl, _ in CONTEXT_METRICS}

# What the athlete is told happened, keyed by (feature, direction). Written
# out per direction because several features invert: a long duration is a
# SLOW rep, and tempo_ratio is lift time over lowering time.
DESCRIBE = {
    ("rom_deg", "low"): "your range of motion was shorter than usual",
    ("rom_deg", "high"): "your range of motion was larger than usual",
    ("peak_flexion_deg", "high"): "you stopped short at the peak of the movement",
    ("peak_flexion_deg", "low"): "you went deeper than usual at the peak",
    ("peak_extension_deg", "low"): "you did not fully extend at the end",
    ("peak_extension_deg", "high"): "you locked out harder than usual",
    ("trunk_lean_mean_deg", "high"): "your torso leaned more than usual",
    ("trunk_lean_mean_deg", "low"): "your torso was more upright than usual",
    ("trunk_lean_max_deg", "high"): "your torso leaned further than usual at its peak",
    ("trunk_lean_max_deg", "low"): "your torso leaned less than usual",
    ("trunk_lean_range_deg", "high"): "your body swayed more than usual",
    ("trunk_lean_range_deg", "low"): "your body stayed stiller than usual",
    ("shoulder_swing_range_deg", "high"): "your upper arm swung more than usual",
    ("shoulder_swing_range_deg", "low"): "your upper arm moved less than usual",
    ("duration_s", "high"): "the rep took longer than usual",
    ("duration_s", "low"): "the rep was faster than usual",
    ("tempo_ratio", "high"): "you lowered the weight faster than you lifted it",
    ("tempo_ratio", "low"): "you lifted faster than you lowered",
    ("peak_velocity_dps", "high"): "you moved faster than usual",
    ("peak_velocity_dps", "low"): "you moved more slowly than usual",
}

# Advice keyed by (feature, direction). Direction is relative to correct-form
# repetitions: "high" means larger than usual, "low" smaller than usual.
ADVICE = {
    ("rom_deg", "low"): "take the movement through its full range before reversing",
    ("rom_deg", "high"): "stop short of over-stretching at the ends of the movement",
    ("peak_flexion_deg", "high"): "finish the movement fully at its peak",
    ("peak_flexion_deg", "low"): "control the peak of the movement instead of collapsing into it",
    ("peak_extension_deg", "low"): "extend fully at the end of each repetition",
    ("peak_extension_deg", "high"): "avoid snapping into a hard lockout",
    ("trunk_lean_mean_deg", "high"): "keep your torso upright and your core braced",
    ("trunk_lean_mean_deg", "low"): "hold the torso angle this exercise calls for",
    ("trunk_lean_max_deg", "high"): "avoid rocking your torso to move the weight",
    ("trunk_lean_max_deg", "low"): "hold the torso angle this exercise calls for",
    ("trunk_lean_range_deg", "high"): "keep your body still and let the target muscles do the work",
    ("trunk_lean_range_deg", "low"): "keep the movement smooth and natural",
    ("shoulder_swing_range_deg", "high"): "keep your upper arm still instead of swinging it",
    ("shoulder_swing_range_deg", "low"): "let the arm follow its natural path",
    ("duration_s", "low"): "slow down and control the whole repetition",
    ("duration_s", "high"): "keep a steady, continuous pace",
    ("tempo_ratio", "high"): "lower the weight under control rather than dropping it",
    ("tempo_ratio", "low"): "lift with control rather than jerking the weight up",
    ("peak_velocity_dps", "high"): "control the weight instead of using momentum",
    ("peak_velocity_dps", "low"): "move with a little more intent through the effort phase",
}

# Share of the anomaly score above which a feature is named as a reason.
CONTRIB_SHARE = 0.20
MAX_REASONS = 3

LOCAL_PROMPT = (
    "You are a precise strength coach talking directly to the "
    "athlete. The image shows the athlete at the peak of the repetition with "
    "the detected skeleton drawn on top; the face may be hidden for privacy. "
    "A measurement system has ALREADY analysed this repetition and compared "
    "it with correct-form repetitions:\n\n{context}\n\n"
    "Write two sentences, speaking to the athlete as 'you'.\n"
    "First, read the final line of the measurements, 'Metrics outside the "
    "reference range'. If it says 'none', your first sentence MUST say the "
    "form matched correct technique, and you must NOT ask for a correction. "
    "If it names metrics, name the most important one and give one specific, "
    "kind correction using 'please'.\n"
    "Then, only if there is a correction, write one specific visual cue about "
    "the flagged area using what you can SEE in the image: body alignment, "
    "posture, or setup relative to the equipment. If the form matched, say "
    "what looked solid instead. Do not praise effort or add encouragement.\n\n"
    "Rules: never state a number. Never judge a metric yourself; only repeat "
    "the verdict given above. Do not describe fingers, palms, grip width or "
    "feet. Do not contradict yourself. Always address the athlete as 'you', "
    "never as 'the athlete', 'the user' or in the third person."
)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text).strip().lower()).strip("_")


# --------------------------------------------------------------------------
# Form detector: the one-class model, fitted once and cached
# --------------------------------------------------------------------------


class FormDetector:
    """
    Mahalanobis distance from correct-form repetitions, as validated in
    train_form_oneclass. At deployment every good repetition is used for
    fitting (no hold-out is needed once the model has been evaluated), and the
    threshold is calibrated to the same target false positive rate.
    """

    def __init__(self, payload: Dict):
        self.p = payload
        self.features: List[str] = payload["features"]
        self.mean = np.asarray(payload["scaler_mean"], float)
        self.scale = np.asarray(payload["scaler_scale"], float)
        self.mu = np.asarray(payload["mu"], float)
        self.prec = np.asarray(payload["prec"], float)
        self.threshold = float(payload["threshold"])

    # -- construction -------------------------------------------------------

    @classmethod
    def build(cls, good_root: Path, exercise: str, target_fpr: float,
              cache: Path, rebuild: bool = False) -> "FormDetector":
        import joblib

        want_front = tc.frontality_bounds(exercise, GATE_FRONT)
        if cache.exists() and not rebuild:
            det = cls(joblib.load(cache))
            have_front = tuple(det.p.get("gate_frontality") or ())
            if det.p.get("exercise") == exercise and \
                    abs(det.p.get("target_fpr", -1) - target_fpr) < 1e-9 and \
                    have_front == tuple(want_front):
                print(f"[detector] loaded {cache.name}: "
                      f"{det.p['n_reps']} reps from {det.p['n_videos']} videos")
                return det
            print("[detector] cached model is for another setting, refitting")

        from sklearn.covariance import LedoitWolf
        from sklearn.preprocessing import StandardScaler
        try:
            from train_form_oneclass import FEATURES, apply_gates, load_reps
        except ImportError as e:
            raise SystemExit(f"Cannot import train_form_oneclass ({e}). "
                             "Keep this script in the same folder as the "
                             "rest of the pipeline.")

        # Same good-only rule as the validated model: never fit on bad-source reps.
        reps = load_reps(good_root, exercise, exclude_incorrect=True)
        if reps.empty:
            raise SystemExit(f"No correct-form metrics for '{exercise}' under "
                             f"{good_root / 'work' / 'metrics'}. Run stage 1 "
                             "and stage 2 on the good videos first.")
        min_front, max_front = tc.frontality_bounds(exercise, GATE_FRONT)
        reps, gates = apply_gates(reps, GATE_MIN_CONF, min_front, max_front)
        # Bench press has 19 usable correct-form reps after gating. The review
        # owners chose to allow that smaller reference rather than refuse the
        # movement, so the floor is 19 rather than 20.
        if len(reps) < 19:
            raise SystemExit(f"Only {len(reps)} usable correct-form reps for "
                             f"'{exercise}'. At least 19 are needed.")

        X = reps[FEATURES].to_numpy(float)
        scaler = StandardScaler().fit(X)
        Xs = scaler.transform(X)
        lw = LedoitWolf().fit(Xs)
        mu = Xs.mean(axis=0)
        d = Xs - mu
        scores = np.einsum("ij,jk,ik->i", d, lw.precision_, d)
        threshold = float(np.quantile(scores, 1.0 - target_fpr))

        payload = {
            "exercise": exercise,
            "features": list(FEATURES),
            "scaler_mean": scaler.mean_.tolist(),
            "scaler_scale": scaler.scale_.tolist(),
            "mu": mu.tolist(),
            "prec": lw.precision_.tolist(),
            "threshold": threshold,
            "target_fpr": target_fpr,
            "n_reps": int(len(reps)),
            "n_videos": int(reps["video_id"].nunique()),
            "gate_frontality": [min_front, max_front],
            "gate_reasons": {k: v for k, v in gates.items()},
            "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        cache.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(payload, cache)
        print(f"[detector] fitted on {payload['n_reps']} reps from "
              f"{payload['n_videos']} videos, threshold {threshold:.2f}, "
              f"saved to {cache}")
        return cls(payload)

    # -- scoring ------------------------------------------------------------

    def score(self, m: Dict) -> Dict:
        x = np.array([float(m[f]) for f in self.features])
        xs = (x - self.mean) / self.scale
        d = xs - self.mu
        contrib = d * (self.prec @ d)
        s = float(d @ self.prec @ d)
        flagged = s > self.threshold
        reasons = []
        if flagged and s > 0:
            for j in np.argsort(contrib)[::-1]:
                share = contrib[j] / s
                if share < CONTRIB_SHARE or len(reasons) >= MAX_REASONS:
                    break
                reasons.append({
                    "feature": self.features[j],
                    "direction": "high" if d[j] > 0 else "low",
                    "share": round(float(share), 3),
                    "value": round(float(x[j]), 2),
                })
        return {"score": round(s, 3), "threshold": round(self.threshold, 3),
                "flagged": bool(flagged), "reasons": reasons}


def gate_reason(m: Dict, features: List[str],
                exercise: Optional[str] = None) -> Optional[Tuple[str, str]]:
    """Same quality gates as training. Returns (code, message for the athlete)."""
    if float(m.get("mean_kp_conf", 1.0)) < GATE_MIN_CONF:
        return ("low_confidence",
                "I couldn't see you clearly on that rep. Step back so your whole body is in frame.")
    fr = m.get("frontality")
    min_front, max_front = tc.frontality_bounds(exercise, GATE_FRONT)
    if fr is not None and np.isfinite(fr) and not (min_front <= fr <= max_front):
        if min_front < GATE_FRONT[0]:
            return ("viewpoint",
                    "Step back so the camera sees your whole body from the side or at an angle.")
        return ("viewpoint",
                "Turn to face the camera a little more so both shoulders are visible.")
    dur = float(m.get("duration_s", 1.0))
    if not (GATE_DURATION[0] <= dur <= GATE_DURATION[1]):
        return ("duration", "That rep was too fast or too slow for me to measure.")
    if float(m.get("rom_deg", 99.0)) <= GATE_MIN_ROM:
        return ("small_movement", "That movement was too small to count as a full rep.")
    if "drive_valid_frac" in m and float(m["drive_valid_frac"]) < GATE_MIN_VALID:
        return ("tracking", "I lost track of your arm or leg during that rep.")
    if not all(np.isfinite(float(m.get(f, np.nan))) for f in features):
        return ("missing", "That rep was hard to measure.")
    return None


# --------------------------------------------------------------------------
# Online repetition tracking
# --------------------------------------------------------------------------


@dataclass
class CompletedRep:
    rep_no: int
    abs_start: int
    abs_peak: int
    abs_end: int
    t_end: float       # stream time of the rep's last frame (for logs)
    wall_end: float    # wall clock when that frame was processed (for latency)
    metrics: Dict


class RepTracker:
    """
    Runs the stage 2 repetition detector over a rolling buffer.

    detect_reps segments a whole series; live, the last repetition in the
    buffer is still in progress. A repetition is confirmed once a later peak
    exists after it, or once its end has stayed put for `settle_s` seconds.
    Repetitions are identified by the absolute frame of their peak, so a rep
    is never reported twice as the buffer slides.
    """

    def __init__(self, exercise: str, fixed_fps: Optional[float],
                 buffer_s: float = 20.0, check_every: int = 5,
                 settle_s: float = 0.6, min_buffer_s: float = 2.0):
        self.exercise = exercise
        self.cfg = config_for(exercise)
        self.fixed_fps = fixed_fps
        self.buffer_s = buffer_s
        self.check_every = check_every
        self.settle_s = settle_s
        self.min_buffer_s = min_buffer_s
        self.rows: collections.deque = collections.deque()
        self.abs_idx: collections.deque = collections.deque()
        self.times: collections.deque = collections.deque()
        self.walls: collections.deque = collections.deque()
        self.emitted_peaks: List[int] = []
        self.n_reps = 0
        self.since_check = 0
        self.last_angle: Optional[float] = None
        self.side: Optional[str] = None
        self.errors = 0

    def fps(self) -> float:
        if self.fixed_fps:
            return float(self.fixed_fps)
        if len(self.times) > 10:
            span = self.times[-1] - self.times[0]
            if span > 0.5:
                return float(np.clip((len(self.times) - 1) / span, 5.0, 60.0))
        return 30.0

    def push(self, abs_i: int, t: float, kp_row: Optional[List[float]],
             wall: Optional[float] = None) -> None:
        if kp_row is None:  # no person: keep the time base, mark as missing
            kp_row = [0.0] + [np.nan, np.nan, 0.0] * 17
        self.rows.append([abs_i] + list(kp_row))
        self.abs_idx.append(abs_i)
        self.times.append(t)
        self.walls.append(time.time() if wall is None else wall)
        cap = int(self.buffer_s * max(self.fps(), 30.0)) + 10
        while len(self.rows) > cap:
            self.rows.popleft(); self.abs_idx.popleft()
            self.times.popleft(); self.walls.popleft()
        self.since_check += 1

    def _frame(self) -> pd.DataFrame:
        df = pd.DataFrame(list(self.rows), columns=tc.keypoint_columns())
        df["frame"] = np.arange(len(df))
        return df

    def poll(self, force: bool = False) -> List[CompletedRep]:
        if not force and self.since_check < self.check_every:
            return []
        self.since_check = 0
        fps = self.fps()
        if len(self.rows) < self.min_buffer_s * fps:
            return []

        df = self._frame()
        try:
            signals, side = compute_signals(df, fps)
        except Exception as e:
            # Never fail silently: a swallowed error here looks like
            # "no reps detected" for the whole session.
            self.errors += 1
            if self.errors == 1 or self.errors % 100 == 0:
                import traceback
                print(f"[tracker] angle computation failed ({self.errors}x): "
                      f"{type(e).__name__}: {e}")
                if self.errors == 1:
                    traceback.print_exc()
            return []
        self.side = side
        drive = self.cfg["drive"]
        series = signals[drive]
        if np.isfinite(series[-1]):
            self.last_angle = float(series[-1])

        reps = detect_reps(series, fps, flexion_is_min=self.cfg["flexion_is_min"],
                           min_rep_s=self.cfg["min_rep_s"])
        n = len(df)
        settle = int(round(self.settle_s * fps))
        min_gap = max(1, int(round(self.cfg["min_rep_s"] * fps / 2)))
        abs_list = list(self.abs_idx)
        times = list(self.times)
        walls = list(self.walls)
        out: List[CompletedRep] = []

        for i, (s, pk, e) in enumerate(reps):
            last = i == len(reps) - 1
            if last and not force and (n - 1 - e) < settle:
                continue
            a_peak = abs_list[pk]
            if any(abs(a_peak - p) <= min_gap for p in self.emitted_peaks):
                continue
            m = rep_metrics(signals, (s, pk, e), fps, drive)
            self.emitted_peaks.append(a_peak)
            if not m:
                continue
            self.n_reps += 1
            m.update({"side": side, "fps": round(fps, 2), "drive_joint": drive,
                      "exercise": self.exercise})
            out.append(CompletedRep(self.n_reps, abs_list[s], a_peak,
                                    abs_list[e], times[e], walls[e], m))
        self.emitted_peaks = self.emitted_peaks[-50:]
        return out


# --------------------------------------------------------------------------
# Frame ring and privacy rendering
# --------------------------------------------------------------------------


class FrameRing:
    """Recent frames, downscaled and JPEG-encoded so 20 s costs ~30 MB, not GB."""

    def __init__(self, seconds: float = 20.0, max_width: int = 640):
        self.max_width = max_width
        self.buf: collections.deque = collections.deque(maxlen=int(seconds * 60))

    def add(self, abs_i: int, frame, kp_row: Optional[List[float]]) -> None:
        import cv2
        h, w = frame.shape[:2]
        scale = min(1.0, self.max_width / float(w))
        small = cv2.resize(frame, None, fx=scale, fy=scale,
                           interpolation=cv2.INTER_AREA) if scale < 1 else frame
        ok, jpg = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if ok:
            self.buf.append((abs_i, jpg.tobytes(), scale, kp_row))

    def get(self, abs_i: int):
        import cv2
        if not self.buf:
            return None, None
        best = min(self.buf, key=lambda r: abs(r[0] - abs_i))
        img = cv2.imdecode(np.frombuffer(best[1], np.uint8), cv2.IMREAD_COLOR)
        kp = None
        if best[3] is not None:
            kp = list(best[3])
            for k in range(17):
                kp[1 + 3 * k] *= best[2]
                kp[2 + 3 * k] *= best[2]
        return img, kp


def _points(kp_row: Optional[List[float]], min_conf: float = 0.5) -> Dict[int, Tuple[int, int]]:
    pts = {}
    if kp_row is None:
        return pts
    for k in range(17):
        x, y, c = kp_row[1 + 3 * k], kp_row[2 + 3 * k], kp_row[3 + 3 * k]
        if c is not None and np.isfinite(x) and np.isfinite(y) and c >= min_conf:
            pts[k] = (int(round(x)), int(round(y)))
    return pts


def draw_skeleton(img, kp_row, color=(0, 220, 255), joint=(255, 90, 90), thick=2):
    import cv2
    pts = _points(kp_row)
    for a, b in tc.COCO_SKELETON:
        if a in pts and b in pts:
            cv2.line(img, pts[a], pts[b], color, thick, cv2.LINE_AA)
    for p in pts.values():
        cv2.circle(img, p, 3 + thick, joint, -1, cv2.LINE_AA)
    return img


def normalize_pose(kp_row: Optional[List[float]]):
    """Hip-centred, torso-length units.

    The same transform is applied to the validated reference poses, so a live
    repetition and its reference can be drawn in one shared frame no matter
    where the athlete stood in the camera.
    """
    if kp_row is None:
        return None
    raw = {}
    for k in range(17):
        raw[k] = (float(kp_row[1 + 3 * k]), float(kp_row[2 + 3 * k]),
                  float(kp_row[3 + 3 * k]))
    if min(raw[5][2], raw[6][2], raw[11][2], raw[12][2]) < 0.3:
        return None
    hipx = (raw[11][0] + raw[12][0]) / 2.0
    hipy = (raw[11][1] + raw[12][1]) / 2.0
    shx = (raw[5][0] + raw[6][0]) / 2.0
    shy = (raw[5][1] + raw[6][1]) / 2.0
    torso = ((hipx - shx) ** 2 + (hipy - shy) ** 2) ** 0.5
    if torso < 10:
        return None
    return [[round((x - hipx) / torso, 4), round((y - hipy) / torso, 4), round(c, 4)]
            for (x, y, c) in (raw[k] for k in range(17))]


def mask_face(img, kp_row):
    """Pixelate the head region found from the nose, eyes and ears."""
    import cv2
    pts = _points(kp_row, min_conf=0.3)
    head = [pts[k] for k in range(5) if k in pts]
    h, w = img.shape[:2]
    if not head:
        return img
    cx = int(np.mean([p[0] for p in head]))
    cy = int(np.mean([p[1] for p in head]))
    if 3 in pts and 4 in pts:
        r = 0.9 * np.hypot(pts[3][0] - pts[4][0], pts[3][1] - pts[4][1])
    elif 5 in pts and 6 in pts:
        r = 0.35 * np.hypot(pts[5][0] - pts[6][0], pts[5][1] - pts[6][1])
    else:
        r = 0.08 * h
    r = int(max(14, r * 1.25))
    x0, y0, x1, y1 = max(0, cx - r), max(0, cy - r), min(w, cx + r), min(h, cy + r)
    if x1 <= x0 or y1 <= y0:
        return img
    roi = img[y0:y1, x0:x1]
    small = cv2.resize(roi, (max(1, roi.shape[1] // 12), max(1, roi.shape[0] // 12)),
                       interpolation=cv2.INTER_LINEAR)
    img[y0:y1, x0:x1] = cv2.resize(small, (roi.shape[1], roi.shape[0]),
                                   interpolation=cv2.INTER_NEAREST)
    return img


def render_for_vlm(img, kp_row, mode: str):
    if img is None:
        return None
    out = img.copy()
    if mode == "raw":
        return out
    if mode == "skeleton":
        out[:] = 0
        return draw_skeleton(out, kp_row, thick=3)
    if mode == "masked":
        out = mask_face(out, kp_row)
    return draw_skeleton(out, kp_row)


# --------------------------------------------------------------------------
# Context, prompt and rule-based feedback
# --------------------------------------------------------------------------


def load_reference(path: Path, exercise: str) -> List[str]:
    try:
        ref = json.loads(Path(path).read_text(encoding="utf-8"))
        steps = ref.get(exercise, {}).get("instructions", [])
        return [s for s in steps if "desired number" not in s.lower()][:5]
    except Exception:
        return []


def build_context(exercise: str, rep_no: int, m: Dict, verdict: Dict,
                  reference: List[str]) -> str:
    """
    Per-metric verdicts come from the form detector itself, so the reason the
    language model is given always matches the reason the rep was flagged.
    Metric lines come first and the technique reference last, so the
    validator's phrase lookup finds the metric lines.
    """
    flagged = {r["feature"]: r["direction"] for r in verdict["reasons"]}
    lines = [f"Exercise: {exercise.replace('_', ' ')}. Repetition {rep_no}, "
             f"side analysed: {m.get('side', 'unknown')}."]
    outside = []
    for key, label, unit in CONTEXT_METRICS:
        if key not in m or not np.isfinite(float(m[key])):
            continue
        v = float(m[key])
        if key in flagged:
            state = "ABOVE" if flagged[key] == "high" else "BELOW"
            outside.append(label)
        else:
            state = "within"
        u = f" {unit}" if unit else ""
        lines.append(f"{label}: {v:.1f}{u}, {state} the reference for correct form.")
    lines.append("Metrics outside the reference range: "
                 + (", ".join(outside) + "." if outside else "none."))
    if reference:
        lines.append("Correct technique for this exercise: " + " ".join(reference))
    return "\n".join(lines)


def rule_feedback(verdict: Dict, rep_no: Optional[int] = None) -> str:
    """Deterministic, kind, second-person feedback from the detector's reasons.

    The rep is corrected, not congratulated. Praise appears only when the
    detector found nothing outside the reference band, because that is the one
    case the measurement actually supports it.
    """
    if not verdict["flagged"]:
        return (
            "Your form matched correct technique on this rep. Keep the same "
            "control on the next one."
        )
    rs = verdict["reasons"]
    if not rs:
        return (
            "This rep moved differently from the correct ones. On the next "
            "rep, please slow down and use a smooth, full movement."
        )
    said = [DESCRIBE.get((r["feature"], r["direction"]),
                         f"your {r['feature']} was unusual") for r in rs]
    what = said[0] if len(said) == 1 else ", ".join(said[:-1]) + " and " + said[-1]
    tip = ADVICE.get((rs[0]["feature"], rs[0]["direction"]),
                     "focus on a controlled, full movement")
    return f"On that rep, {what}. Next rep, please {tip}."


# Third-person phrasings a language model may slip into. Each is rewritten to
# direct second-person coaching so the athlete is always spoken *to*.
_THIRD_PERSON = (
    # Verb agreement first, so "The athlete is" becomes "You are", not "You is".
    (r"\bThe athlete is\b", "You are"),
    (r"\bthe athlete is\b", "you are"),
    (r"\bThe athlete was\b", "You were"),
    (r"\bthe athlete was\b", "you were"),
    (r"\bThe athlete has\b", "You have"),
    (r"\bthe athlete has\b", "you have"),
    (r"\bThe lifter is\b", "You are"),
    (r"\bthe lifter is\b", "you are"),
    (r"\bThe lifter was\b", "You were"),
    (r"\bthe lifter was\b", "you were"),
    (r"\bThe lifter has\b", "You have"),
    (r"\bthe lifter has\b", "you have"),
    (r"\bThe user is\b", "You are"),
    (r"\bthe user is\b", "you are"),
    (r"\bThe user was\b", "You were"),
    (r"\bthe user was\b", "you were"),
    (r"\bThe user has\b", "You have"),
    (r"\bthe user has\b", "you have"),
    (r"\bThey are\b", "You are"),
    (r"\bthey are\b", "you are"),
    (r"\bThey're\b", "You're"),
    (r"\bthey're\b", "you're"),
    (r"\bHe is\b", "You are"),
    (r"\bhe is\b", "you are"),
    (r"\bShe is\b", "You are"),
    (r"\bshe is\b", "you are"),
    (r"\bThe athlete's\b", "Your"),
    (r"\bthe athlete's\b", "your"),
    (r"\bThe athlete\b", "You"),
    (r"\bthe athlete\b", "you"),
    (r"\bThe lifter's\b", "Your"),
    (r"\bthe lifter's\b", "your"),
    (r"\bThe lifter\b", "You"),
    (r"\bthe lifter\b", "you"),
    (r"\bThe user's\b", "Your"),
    (r"\bthe user's\b", "your"),
    (r"\bThe user\b", "You"),
    (r"\bthe user\b", "you"),
    (r"\bTheir\b", "Your"),
    (r"\btheir\b", "your"),
    (r"\bThey\b", "You"),
    (r"\bthey\b", "you"),
)

_MATCH_MARKERS = (
    "matched", "correct technique", "no correction needed",
    "nothing to correct", "within the reference on every",
)
_CORRECTION_MARKERS = (
    "please", "try to", "focus on", "adjust", "avoid", "keep your",
    "brace", "lower your", "raise your", "slow down", "control your",
)


def feedback_matches_kind(text: str, kind: str) -> bool:
    """Whether model text agrees with the detector's verdict.

    The model is allowed to coach, not to overrule the measurement. A matched
    rep must say the form matched; a flagged rep must contain a correction.
    When it disagrees, the caller falls back to the deterministic text.
    """
    lowered = text.lower()
    if kind == "good":
        return (
            any(marker in lowered for marker in _MATCH_MARKERS)
            and not any(marker in lowered for marker in _CORRECTION_MARKERS)
        )
    if kind == "flagged":
        return (
            any(marker in lowered for marker in _CORRECTION_MARKERS)
            and "matched correct technique" not in lowered
        )
    return True


def warm_feedback(text: str) -> str:
    """Post-process model text so it speaks directly to the athlete.

    The validator already removed numbers and contradictions. This only fixes
    the *voice*; it never adds praise, so a corrective reply stays corrective.
    """
    if not text:
        return text
    out = text
    for pattern, replacement in _THIRD_PERSON:
        out = re.sub(pattern, replacement, out)
    lowered = out.lower()
    if "you" not in lowered and "your" not in lowered:
        out = "For your next rep: " + out
    return re.sub(r"\s+", " ", out).strip()


# --------------------------------------------------------------------------
# Background coach: the language model never blocks the camera
# --------------------------------------------------------------------------


@dataclass
class CoachJob:
    rep_no: int
    t_rep_end: float   # wall clock, for latency
    image_path: Path
    context: str
    prompt: str
    fallback: str
    kind: str = "flagged"   # good | flagged, so the result never guesses from text


class Coach(threading.Thread):
    """
    One slot waiting, one running. A newer rep replaces a rep still waiting;
    the replaced one is answered with rule-based feedback instead.
    """

    def __init__(self, ask_fn: Callable, on_result: Callable, on_skip: Callable):
        super().__init__(daemon=True)
        self.ask_fn = ask_fn
        self.on_result = on_result
        self.on_skip = on_skip
        self.cv = threading.Condition()
        self.pending: Optional[CoachJob] = None
        self.busy = False
        self.stopping = False
        try:
            from validator import generate_validated
            self.generate = generate_validated
        except Exception:
            self.generate = None

    def submit(self, job: CoachJob) -> None:
        with self.cv:
            if self.pending is not None:
                self.on_skip(self.pending)
            self.pending = job
            self.cv.notify()

    def idle(self) -> bool:
        with self.cv:
            return self.pending is None and not self.busy

    def stop(self) -> None:
        with self.cv:
            self.stopping = True
            self.cv.notify()

    def _run_one(self, job: CoachJob) -> Dict:
        t0 = time.time()
        res = None
        if self.generate is not None:
            try:
                res = self.generate(self.ask_fn, job.image_path, job.prompt, job.context)
            except TypeError:
                res = None
        if res is None:  # minimal local check if the validator cannot be used
            out = self.ask_fn(job.image_path, job.prompt)
            ok = not re.search(r"\d", out["text"]) and len(out["text"].split()) >= 6
            res = {"feedback": out["text"] if ok else job.fallback,
                   "source": "model" if ok else "fallback",
                   "n_attempts": 1, "attempts": [{"text": out["text"], "ok": ok}]}
        if res.get("source") == "fallback":
            # The validator's own fallback reads the band wording; the
            # detector's reasons are the authority here, so use those.
            res["feedback"] = job.fallback
        res["vlm_seconds"] = round(time.time() - t0, 2)
        return res

    def run(self) -> None:
        while True:
            with self.cv:
                while self.pending is None and not self.stopping:
                    self.cv.wait()
                if self.pending is None and self.stopping:
                    return
                job, self.pending = self.pending, None
                self.busy = True
            try:
                res = self._run_one(job)
            except Exception as e:  # never let one bad call kill the coach
                res = {"feedback": job.fallback, "source": "error",
                       "error": f"{type(e).__name__}: {e}", "n_attempts": 0}
            self.on_result(job, res)
            with self.cv:
                self.busy = False


# --------------------------------------------------------------------------
# Pose estimation
# --------------------------------------------------------------------------


class PoseEstimator:
    """The same detector and person selection as stage 1, one frame at a time."""

    def __init__(self, weights: str, device: Optional[str], imgsz: int = 640):
        from ultralytics import YOLO
        self.model = YOLO(weights)
        if device is None:
            try:
                import torch
                device = "0" if torch.cuda.is_available() else "cpu"
            except Exception:
                device = "cpu"
        self.device = device
        self.imgsz = imgsz
        print(f"[pose] running on {'GPU ' + device if device != 'cpu' else 'CPU'}")
        if device == "cpu":
            print("[pose] WARNING: no CUDA device found; pose will be several times slower")

    def __call__(self, frame) -> Optional[List[float]]:
        res = self.model.predict(frame, imgsz=self.imgsz, conf=0.25,
                                 verbose=False, device=self.device)[0]
        kps, boxes = getattr(res, "keypoints", None), getattr(res, "boxes", None)
        if kps is None or kps.data is None or len(kps.data) == 0:
            return None
        data = kps.data.cpu().numpy()
        if data.shape[0] > 1 and boxes is not None and boxes.conf is not None:
            best = int(np.argmax(boxes.conf.cpu().numpy()))
        else:
            best = 0
        person = data[best]
        conf = person[:, 2] if person.shape[1] > 2 else np.ones(17)
        det = float(boxes.conf.cpu().numpy()[best]) if boxes is not None and \
            boxes.conf is not None and len(boxes.conf) > best else float(conf.mean())
        row = [det]
        for k in range(17):
            row += [float(person[k, 0]), float(person[k, 1]), float(conf[k])]
        return row


# --------------------------------------------------------------------------
# Session log
# --------------------------------------------------------------------------


class SessionLog:
    REP_COLS = ["rep_no", "t_end_s", "abs_start", "abs_peak", "abs_end", "side",
                "gate", "score", "threshold", "flagged", "reasons", "trigger"]

    def __init__(self, root: Path, exercise: str, features: List[str]):
        stamp = time.strftime("%Y%m%d_%H%M%S")
        self.dir = root / f"{stamp}_{exercise}"
        (self.dir / "vlm_frames").mkdir(parents=True, exist_ok=True)
        self.features = features
        self.lock = threading.Lock()
        self.rep_f = open(self.dir / "reps.csv", "w", newline="", encoding="utf-8")
        self.rep_w = csv.DictWriter(self.rep_f, fieldnames=self.REP_COLS + features
                                    + ["mean_kp_conf", "frontality"],
                                    extrasaction="ignore")
        self.rep_w.writeheader()
        self.fb_f = open(self.dir / "feedback.jsonl", "a", encoding="utf-8")

    def rep(self, row: Dict) -> None:
        with self.lock:
            self.rep_w.writerow(row)
            self.rep_f.flush()
            os.fsync(self.rep_f.fileno())

    def feedback(self, rec: Dict) -> None:
        with self.lock:
            self.fb_f.write(json.dumps(rec, default=str) + "\n")
            self.fb_f.flush()
            os.fsync(self.fb_f.fileno())

    def close(self, summary: Dict) -> None:
        with self.lock:
            self.rep_f.close()
            self.fb_f.close()
        (self.dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str))


# --------------------------------------------------------------------------
# The pipeline: the arrows of the architecture diagram
# --------------------------------------------------------------------------


@dataclass
class Feedback:
    rep_no: int
    text: str
    kind: str          # good | flagged | unscored | pending
    source: str        # rules | model | fallback | skipped | gate | error
    t: float = field(default_factory=time.time)


class LivePipeline:
    def __init__(self, exercise: str, detector: FormDetector,
                 pose: Callable, session: SessionLog,
                 ask_fn: Optional[Callable], vlm_on: str, privacy: str,
                 reference: List[str], prompt_template: str,
                 fixed_fps: Optional[float], buffer_s: float = 20.0):
        self.exercise = exercise
        self.detector = detector
        self.pose = pose
        self.log = session
        self.vlm_on = vlm_on
        self.privacy = privacy
        self.reference = reference
        self.prompt_template = prompt_template
        self.tracker = RepTracker(exercise, fixed_fps, buffer_s=buffer_s)
        self.ring = FrameRing(buffer_s)
        self.abs_i = 0
        self.last_kp: Optional[List[float]] = None
        self.latest: Optional[Feedback] = None
        self.lock = threading.Lock()
        self.stats = collections.Counter()
        self.pose_ms: List[float] = []
        self.delays: Dict[str, List[float]] = collections.defaultdict(list)
        self.vlm_seconds: List[float] = []
        self.rep_poses: Dict[int, Dict] = {}
        self.coach: Optional[Coach] = None
        if ask_fn is not None:
            self.coach = Coach(ask_fn, self._on_coach, self._on_skip)
            self.coach.start()

    # -- feedback plumbing ---------------------------------------------------

    def _emit(self, fb: Feedback, extra: Dict) -> None:
        with self.lock:
            self.latest = fb
        rec = {"rep_no": fb.rep_no, "text": fb.text, "kind": fb.kind,
               "source": fb.source, "time": fb.t}
        rec.update(extra)
        self.log.feedback(rec)

    def _on_coach(self, job: CoachJob, res: Dict) -> None:
        delay = time.time() - job.t_rep_end
        src = res.get("source", "model")
        self.stats[f"coach_{src}"] += 1
        self.delays["vlm"].append(delay)
        if "vlm_seconds" in res:
            self.vlm_seconds.append(res["vlm_seconds"])
        text = res["feedback"]
        source = src
        if src == "model":
            # Fix the voice even if the model slipped into third person.
            text = warm_feedback(text)
            # And do not let it invent a correction the detector did not find.
            if not feedback_matches_kind(text, job.kind):
                text = job.fallback
                source = "rules"
        self._emit(Feedback(job.rep_no, text, job.kind, source),
                   {"delay_s": round(delay, 2), "vlm_seconds": res.get("vlm_seconds"),
                    "attempts": res.get("n_attempts"),
                    "attempt_log": res.get("attempts"),
                    "image": str(job.image_path), "context": job.context})

    def _on_skip(self, job: CoachJob) -> None:
        self.stats["coach_skipped"] += 1
        self._emit(Feedback(job.rep_no, job.fallback, job.kind, "skipped"),
                   {"delay_s": round(time.time() - job.t_rep_end, 2),
                    "note": "coach busy with an earlier rep; rule-based feedback used"})

    # -- per-repetition decision: the diamond in the diagram -----------------

    def _handle_rep(self, rep: CompletedRep) -> None:
        m = rep.metrics
        row = {"rep_no": rep.rep_no, "t_end_s": round(rep.t_end, 3),
               "abs_start": rep.abs_start, "abs_peak": rep.abs_peak,
               "abs_end": rep.abs_end, "side": m.get("side")}
        row.update({k: m.get(k) for k in self.detector.features
                    + ["mean_kp_conf", "frontality"]})
        self.stats["reps"] += 1

        gate = gate_reason(m, self.detector.features,
                           self.detector.p.get("exercise"))
        if gate:
            self.stats["unscored"] += 1
            row.update({"gate": gate[0], "trigger": "none"})
            self.log.rep(row)
            self._emit(Feedback(rep.rep_no, gate[1], "unscored", "gate"),
                       {"gate": gate[0], "delay_s": round(time.time() - rep.wall_end, 3)})
            return

        verdict = self.detector.score(m)
        self.stats["flagged" if verdict["flagged"] else "good"] += 1
        fallback = rule_feedback(verdict, rep.rep_no)
        to_vlm = self.coach is not None and (
            verdict["flagged"] or self.vlm_on == "every-rep")
        row.update({"gate": "", "score": verdict["score"],
                    "threshold": verdict["threshold"], "flagged": verdict["flagged"],
                    "reasons": "; ".join(f"{r['feature']} {r['direction']} "
                                         f"({r['share'] * 100:.0f}%)"
                                         for r in verdict["reasons"]),
                    "trigger": "vlm" if to_vlm else "rules"})
        self.log.rep(row)

        # Keep the peak pose even when the language model is not called, so the
        # result page can draw this rep beside its validated reference.
        img, kp = self.ring.get(rep.abs_peak)
        pose = normalize_pose(kp)
        if pose is not None:
            self.rep_poses[rep.rep_no] = {"side": m.get("side"), "points": pose}

        kind = "flagged" if verdict["flagged"] else "good"
        if not to_vlm:
            self.delays["rules"].append(time.time() - rep.wall_end)
            self._emit(Feedback(rep.rep_no, fallback, kind, "rules"),
                       {"score": verdict["score"], "reasons": verdict["reasons"],
                        "delay_s": round(time.time() - rep.wall_end, 3)})
            return

        img, kp = self.ring.get(rep.abs_peak)
        shown = render_for_vlm(img, kp, self.privacy)
        if shown is None:
            self._emit(Feedback(rep.rep_no, fallback, kind, "rules"),
                       {"note": "no frame available for the model"})
            return
        import cv2
        path = self.log.dir / "vlm_frames" / f"rep{rep.rep_no:03d}.jpg"
        cv2.imwrite(str(path), shown, [cv2.IMWRITE_JPEG_QUALITY, 90])
        context = build_context(self.exercise, rep.rep_no, m, verdict, self.reference)
        prompt = self.prompt_template.format(context=context)
        with self.lock:  # show something at once while the model thinks
            self.latest = Feedback(rep.rep_no, fallback, kind, "pending")
        self.coach.submit(CoachJob(rep.rep_no, rep.wall_end, path, context,
                                   prompt, fallback, kind))

    # -- the frame loop body -------------------------------------------------

    def process(self, frame, t: float) -> None:
        t0 = time.perf_counter()
        kp = self.pose(frame)
        self.pose_ms.append((time.perf_counter() - t0) * 1000.0)
        self.last_kp = kp
        self.ring.add(self.abs_i, frame, kp)
        self.tracker.push(self.abs_i, t, kp)
        self.abs_i += 1
        for rep in self.tracker.poll():
            self._handle_rep(rep)

    def finish(self, wait_s: float) -> None:
        for rep in self.tracker.poll(force=True):
            self._handle_rep(rep)
        if self.coach is not None:
            deadline = time.time() + wait_s
            while not self.coach.idle() and time.time() < deadline:
                time.sleep(0.2)
            self.coach.stop()

    def write_poses(self) -> None:
        """Save the normalised peak pose of each rep for the result page."""
        if not self.rep_poses:
            return
        payload = {"exercise": self.exercise,
                   "reps": {str(k): v for k, v in sorted(self.rep_poses.items())}}
        (self.log.dir / "poses.json").write_text(json.dumps(payload, indent=1))

    def summary(self, wall_s: float, source: str) -> Dict:
        # The first frames include GPU initialisation and model warm-up, which
        # can take seconds. They are reported separately, not averaged in.
        warm = 10
        steady = self.pose_ms[warm:] if len(self.pose_ms) > 2 * warm else self.pose_ms
        pm = np.array(steady) if steady else np.array([np.nan])

        def stat(v):
            v = np.array(v, float)
            if v.size == 0:
                return None
            return {"n": int(v.size), "mean": round(float(v.mean()), 3),
                    "p95": round(float(np.percentile(v, 95)), 3)}

        return {
            "exercise": self.exercise, "source": source,
            "frames": self.abs_i, "wall_seconds": round(wall_s, 1),
            "processed_fps": round(self.abs_i / wall_s, 2) if wall_s > 0 else None,
            "pose_ms": {"median": round(float(np.nanmedian(pm)), 2),
                        "mean": round(float(np.nanmean(pm)), 2),
                        "p95": round(float(np.nanpercentile(pm, 95)), 2),
                        "first_frame": round(float(self.pose_ms[0]), 1) if self.pose_ms else None,
                        "warmup_frames_excluded": warm if len(self.pose_ms) > 2 * warm else 0,
                        "device": getattr(self.pose, "device", "unknown")},
            "counts": dict(self.stats),
            "feedback_delay_s": {k: stat(v) for k, v in self.delays.items()},
            "vlm_call_seconds": stat(self.vlm_seconds),
            "detector": {"n_reps": self.detector.p["n_reps"],
                         "n_videos": self.detector.p["n_videos"],
                         "threshold": self.detector.threshold,
                         "target_fpr": self.detector.p["target_fpr"]},
            "vlm_on": self.vlm_on if self.coach else "disabled",
            "privacy": self.privacy,
        }

    # -- on-screen overlay ---------------------------------------------------

    def annotate(self, frame, fps_now: float, paused: bool = False,
                 protect_face: bool = False):
        import cv2
        img = frame.copy()
        # The recorded preview is watched by a person, not just the model, so it
        # gets the same privacy treatment: pixelate the head before the skeleton
        # is drawn so the joints stay legible on top of the masked area.
        if protect_face and self.privacy == "masked":
            img = mask_face(img, self.last_kp)
        draw_skeleton(img, self.last_kp)
        h, w = img.shape[:2]
        s = max(0.7, w / 1280.0)

        def put(text, y, color=(255, 255, 255), scale=0.6):
            cv2.putText(img, text, (12, y), cv2.FONT_HERSHEY_SIMPLEX, scale * s,
                        (0, 0, 0), int(4 * s), cv2.LINE_AA)
            cv2.putText(img, text, (12, y), cv2.FONT_HERSHEY_SIMPLEX, scale * s,
                        color, max(1, int(1.5 * s)), cv2.LINE_AA)

        ang = self.tracker.last_angle
        put(f"{self.exercise.replace('_', ' ')}   reps {self.stats['reps']}   "
            f"flagged {self.stats['flagged']}   {fps_now:4.1f} fps"
            + ("   PAUSED" if paused else ""), int(28 * s), scale=0.7)
        if ang is not None:
            put(f"{self.tracker.cfg['drive']} angle {ang:5.1f} deg", int(56 * s))
        if self.coach is not None and not self.coach.idle():
            put("coach is thinking...", int(84 * s), (120, 220, 255))

        with self.lock:
            fb = self.latest
        if fb is not None:
            color = {"good": (90, 220, 90), "flagged": (60, 170, 255),
                     "unscored": (200, 200, 200)}.get(fb.kind, (255, 255, 255))
            lines = textwrap.wrap(f"Rep {fb.rep_no}: {fb.text}",
                                  width=max(30, int(70 * w / 1280)))[:5]
            y0 = h - int((len(lines) * 26 + 18) * s)
            overlay = img.copy()
            cv2.rectangle(overlay, (0, y0 - int(22 * s)), (w, h), (0, 0, 0), -1)
            img = cv2.addWeighted(overlay, 0.55, img, 0.45, 0)
            for i, ln in enumerate(lines):
                cv2.putText(img, ln, (12, y0 + int(i * 26 * s)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.62 * s, color,
                            max(1, int(1.6 * s)), cv2.LINE_AA)
        return img


# --------------------------------------------------------------------------
# Video sources
# --------------------------------------------------------------------------


class LatestFrameReader:
    """
    For a live camera, always hand the loop the newest frame. Without this,
    a pipeline slower than the camera falls further behind every second.
    """

    def __init__(self, cap):
        self.cap = cap
        self.frame = None
        self.t = 0.0
        self.ok = True
        self.lock = threading.Lock()
        self.new = threading.Event()
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while self.ok:
            ok, f = self.cap.read()
            if not ok:
                self.ok = False
                self.new.set()
                return
            with self.lock:
                self.frame, self.t = f, time.time()
            self.new.set()

    def read(self, timeout: float = 2.0):
        if not self.new.wait(timeout):
            return False, None, 0.0
        self.new.clear()
        with self.lock:
            return self.frame is not None, self.frame, self.t


def open_source(src: str):
    import cv2
    is_cam = src.isdigit()
    cap = cv2.VideoCapture(int(src) if is_cam else src)
    if not cap.isOpened():
        raise SystemExit(f"Could not open video source: {src}")
    is_file = (not is_cam) and Path(src).exists()
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    if is_file and (fps <= 1 or fps > 240):
        fps = 30.0
    if not is_file:
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap, is_file, (fps if is_file else None)


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------


def make_vlm(key: str):
    try:
        from stage5_vlm_benchmark import VLMRunner, FEEDBACK_PROMPT_TEMPLATE
    except Exception as e:
        raise SystemExit(f"Cannot load the VLM runner ({type(e).__name__}: {e}). "
                         "Fix the transformers install, or run with --vlm none.")
    try:
        runner = VLMRunner(key, max_new_tokens=160)
    except TypeError:
        runner = VLMRunner(key)
    runner.load()
    return runner.ask, FEEDBACK_PROMPT_TEMPLATE


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--source", default="0",
                    help="webcam index, video file, or stream URL")
    ap.add_argument("--exercise", required=True)
    ap.add_argument("--good-root", required=True,
                    help="project root whose work/metrics holds correct-form reps")
    ap.add_argument("--pose-model", default="yolo26n-pose.pt")
    ap.add_argument("--device", default=None, help="0 for GPU, cpu for CPU")
    ap.add_argument("--vlm", default="qwen", choices=["qwen", "llava", "none"])
    ap.add_argument("--vlm-on", default="flagged", choices=["flagged", "every-rep"])
    ap.add_argument("--privacy", default="masked",
                    choices=["masked", "overlay", "skeleton", "raw"])
    ap.add_argument("--prompt", default="pipeline", choices=["pipeline", "local"],
                    help="pipeline = stage 5's current template; local = the one in this file")
    ap.add_argument("--reference", default=str(HERE / "exercise_reference.json"))
    ap.add_argument("--target-fpr", type=float, default=0.05)
    ap.add_argument("--rebuild-detector", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--buffer-seconds", type=float, default=20.0)
    ap.add_argument("--no-display", action="store_true")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--realtime", action="store_true",
                    help="play a video file at its own speed instead of as fast as possible")
    ap.add_argument("--max-seconds", type=float, default=None)
    ap.add_argument("--wait-coach", type=float, default=120.0,
                    help="at the end, seconds to wait for the language model to finish")
    args = ap.parse_args()

    import cv2

    exercise = slugify(args.exercise)
    good_root = Path(args.good_root)
    cache = good_root / "work" / "form_model" / exercise / f"live_detector_fpr{args.target_fpr:g}.joblib"
    detector = FormDetector.build(good_root, exercise, args.target_fpr, cache,
                                  rebuild=args.rebuild_detector)

    reference = load_reference(Path(args.reference), exercise)
    if not reference:
        print(f"[note] no technique reference for '{exercise}' in {args.reference}")

    ask_fn, template = None, LOCAL_PROMPT
    if args.vlm != "none":
        print(f"[vlm] loading {args.vlm} (first load can take a minute)...")
        ask_fn, pipeline_template = make_vlm(args.vlm)
        if args.prompt == "pipeline" and "{context}" in pipeline_template:
            template = pipeline_template
    print(f"[pose] loading {args.pose_model}")
    pose = PoseEstimator(args.pose_model, args.device)

    out_root = Path(args.out) if args.out else good_root / "work" / "live_sessions"
    session = SessionLog(out_root, exercise, detector.features)
    print(f"[session] {session.dir}")

    cap, is_file, file_fps = open_source(args.source)
    reader = None if is_file else LatestFrameReader(cap)
    pipe = LivePipeline(exercise, detector, pose, session, ask_fn, args.vlm_on,
                        args.privacy, reference, template, file_fps,
                        buffer_s=args.buffer_seconds)

    writer = None
    win = "Posture coach"
    t_start = time.time()
    fps_ema, last_t, paused = 0.0, None, False
    frame_i = 0
    try:
        while True:
            if paused:
                key = cv2.waitKey(50) & 0xFF
                if key == ord(" "):
                    paused = False
                elif key == ord("q"):
                    break
                continue

            if is_file:
                ok, frame = cap.read()
                t = frame_i / file_fps if ok else 0.0
            else:
                ok, frame, t = reader.read()
                t -= t_start
            if not ok or frame is None:
                break
            if args.realtime and is_file:
                lag = (t_start + t) - time.time()
                if lag > 0:
                    time.sleep(lag)

            pipe.process(frame, t)
            frame_i += 1

            now = time.time()
            if last_t is not None:
                inst = 1.0 / max(1e-6, now - last_t)
                fps_ema = inst if fps_ema == 0 else 0.9 * fps_ema + 0.1 * inst
            last_t = now

            if not args.no_display or args.record:
                vis = pipe.annotate(frame, fps_ema, protect_face=args.record)
                if args.record:
                    if writer is None:
                        h, w = vis.shape[:2]
                        writer = cv2.VideoWriter(
                            str(session.dir / "annotated.mp4"),
                            cv2.VideoWriter_fourcc(*"mp4v"),
                            file_fps or max(10.0, round(fps_ema) or 30.0), (w, h))
                    writer.write(vis)
                if not args.no_display:
                    cv2.imshow(win, vis)
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord("q"):
                        break
                    if key == ord(" "):
                        paused = True

            if args.max_seconds and (now - t_start) > args.max_seconds:
                break
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        print("[session] finishing: scoring the last rep and waiting for the coach...")
        pipe.finish(args.wait_coach)
        if reader is not None:
            reader.ok = False
        cap.release()
        if writer is not None:
            writer.release()
        if not args.no_display:
            cv2.destroyAllWindows()
        summary = pipe.summary(time.time() - t_start, args.source)
        pipe.write_poses()
        session.close(summary)
        c = summary["counts"]
        print(f"\nReps {c.get('reps', 0)}: {c.get('good', 0)} good, "
              f"{c.get('flagged', 0)} flagged, {c.get('unscored', 0)} unscored")
        print(f"Processed {summary['processed_fps']} fps, pose "
              f"{summary['pose_ms']['mean']} ms per frame")
        if summary["vlm_call_seconds"]:
            print(f"Language model: {summary['vlm_call_seconds']['mean']} s per call")
        print(f"Session saved to {session.dir}")


if __name__ == "__main__":
    main()
