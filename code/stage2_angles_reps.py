"""
stage2_angles_reps.py
Turn raw keypoints into biomechanics: joint angles, repetitions, per-rep metrics.

This file is the answer to your supervisor's question "what is the math".
Every number the system later judges form with is produced here.

Output   : work/metrics/<exercise>/<video_id>.csv.gz  (one row per repetition)
Resumable: yes, per video.

Usage
-----
python stage2_angles_reps.py --exercises "barbell biceps curl"
python stage2_angles_reps.py                # every video that stage 1 finished
python stage2_angles_reps.py --self-test    # verify the math on synthetic data
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

import thesis_common as tc
from thesis_common import KP

# --------------------------------------------------------------------------
# 1. Geometry
# --------------------------------------------------------------------------

MIN_KP_CONF = 0.5  # keypoints below this are treated as missing, not as zeros


def joint_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """
    Interior angle at joint B, in degrees, for point triples A-B-C.

        theta = arccos( (v1 . v2) / (|v1| |v2|) ),  v1 = A - B,  v2 = C - B

    Inputs are (n_frames, 2) arrays. NaN in, NaN out.
    Angles are scale invariant, so body size and camera distance do not
    matter. Camera viewpoint does, which is what `frontality` below tracks.
    """
    v1 = a - b
    v2 = c - b
    n1 = np.linalg.norm(v1, axis=-1)
    n2 = np.linalg.norm(v2, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        cos = np.sum(v1 * v2, axis=-1) / (n1 * n2)
    cos = np.clip(cos, -1.0, 1.0)
    out = np.degrees(np.arccos(cos))
    out[(n1 == 0) | (n2 == 0)] = np.nan
    return out


def angle_to_vertical(frm: np.ndarray, to: np.ndarray) -> np.ndarray:
    """
    Angle in degrees between the vector frm->to and image-up (0, -1).
    0 degrees means perfectly upright. Used for trunk lean.
    Image coordinates have y increasing downward, hence the -1.
    """
    v = to - frm
    n = np.linalg.norm(v, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        cos = (-v[..., 1]) / n
    cos = np.clip(cos, -1.0, 1.0)
    out = np.degrees(np.arccos(cos))
    out[n == 0] = np.nan
    return out


def get_points(df: pd.DataFrame, name: str, min_conf: float = MIN_KP_CONF) -> np.ndarray:
    """
    (n_frames, 2) array for one keypoint. Low-confidence rows and frames where
    the arm segments collapse are set to NaN.

    Confidence alone is not enough: a wrist that snaps onto the elbow can keep
    a high detector score while producing an impossible elbow angle. Limb
    lengths are checked against the video's own median, so no body-size or
    camera assumption is involved.
    """
    xy = np.array(df[[f"{name}_x", f"{name}_y"]].to_numpy(dtype=float),
                  dtype=float, copy=True)
    bad = df[f"{name}_c"].to_numpy(dtype=float) < min_conf
    xy[bad] = np.nan

    parts = name.split("_")
    if len(parts) == 2 and parts[0] in ("left", "right") \
            and parts[1] in ("shoulder", "elbow", "wrist"):
        xy[limb_outlier_frames(df, min_conf)[parts[0]]] = np.nan
    return xy


def midpoint(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    return (p + q) / 2.0


def _masked_xy(df: pd.DataFrame, name: str,
               min_conf: float = MIN_KP_CONF) -> np.ndarray:
    """Confidence-masked coordinates without the geometric check."""
    xy = np.array(df[[f"{name}_x", f"{name}_y"]].to_numpy(dtype=float),
                  dtype=float, copy=True)
    xy[df[f"{name}_c"].to_numpy(dtype=float) < min_conf] = np.nan
    return xy


def _arm_lengths(df: pd.DataFrame, side: str,
                 min_conf: float = MIN_KP_CONF) -> Tuple[np.ndarray, np.ndarray]:
    """Upper arm and forearm length, divided by torso length, per frame."""
    s = _masked_xy(df, f"{side}_shoulder", min_conf)
    e = _masked_xy(df, f"{side}_elbow", min_conf)
    w = _masked_xy(df, f"{side}_wrist", min_conf)
    sh = midpoint(_masked_xy(df, "left_shoulder", min_conf),
                  _masked_xy(df, "right_shoulder", min_conf))
    hip = midpoint(_masked_xy(df, "left_hip", min_conf),
                   _masked_xy(df, "right_hip", min_conf))
    torso = np.linalg.norm(sh - hip, axis=-1)
    torso[~np.isfinite(torso) | (torso < 1e-6)] = np.nan
    upper = np.linalg.norm(s - e, axis=-1) / torso
    fore = np.linalg.norm(e - w, axis=-1) / torso
    return upper, fore


def limb_outlier_frames(df: pd.DataFrame, min_conf: float = MIN_KP_CONF,
                        tol: float = 0.25) -> Dict[str, np.ndarray]:
    """
    Frames where an arm segment departs from its own median by more than tol.

    Limb lengths are near constant for one performer. A collapsed wrist makes
    the forearm suddenly short; a jumped elbow makes both segments change.
    """
    out: Dict[str, np.ndarray] = {}
    for side in ("left", "right"):
        bad = np.zeros(len(df), dtype=bool)
        for length in _arm_lengths(df, side, min_conf):
            finite = np.isfinite(length)
            if finite.sum() < 5:
                continue
            med = float(np.nanmedian(length[finite]))
            if med <= 1e-6:
                continue
            bad |= finite & (np.abs(length - med) > tol * med)
        out[side] = bad
    return out


def arm_instability(df: pd.DataFrame, side: str,
                    min_conf: float = MIN_KP_CONF) -> float:
    """Combined coefficient of variation of the two arm segments."""
    cvs = []
    for length in _arm_lengths(df, side, min_conf):
        x = length[np.isfinite(length)]
        if x.size >= 5 and np.mean(x) > 0:
            cvs.append(float(np.std(x) / np.mean(x)))
        else:
            cvs.append(1.0)
    return float(np.mean(cvs))


def smooth(series: np.ndarray, fps: float, max_gap_s: float = 0.25) -> np.ndarray:
    """
    Fill short tracking dropouts by interpolation, then low pass filter.
    Long gaps stay NaN, because inventing data across them would be fabrication.
    """
    s = pd.Series(series, dtype=float)
    max_gap = max(1, int(round(max_gap_s * fps)))
    s = s.interpolate(limit=max_gap, limit_direction="both")

    valid = s.notna().to_numpy()
    if valid.sum() < 5:
        return np.array(s.to_numpy(), dtype=float, copy=True)

    win = int(round(0.2 * fps))          # 200 ms window
    win = max(5, win | 1)                # odd, at least 5
    if win >= valid.sum():
        win = max(5, (valid.sum() - 1) | 1)

    try:
        from scipy.signal import savgol_filter
        filled = np.array(s.interpolate(limit_direction="both").to_numpy(),
                          dtype=float, copy=True)
        out = savgol_filter(filled, window_length=win, polyorder=2, mode="nearest")
    except Exception:
        out = s.rolling(win, center=True, min_periods=1).mean().to_numpy()

    # pandas 3 can hand back a read-only array; the caller clamps in place.
    out = np.array(out, dtype=float, copy=True)
    out[~valid] = np.nan
    return out


# --------------------------------------------------------------------------
# 2. Per exercise configuration
# --------------------------------------------------------------------------
# `drive` is the angle whose oscillation defines a repetition.
# `flexion_is_min` says whether the effort phase is a dip or a peak in that
# signal. For a curl the elbow angle DROPS when you lift, so it is a dip.

EXERCISE_CONFIG: Dict[str, dict] = {
    "barbell_biceps_curl": {"drive": "elbow", "flexion_is_min": True,  "min_rep_s": 0.8},
    "hammer_curl":         {"drive": "elbow", "flexion_is_min": True,  "min_rep_s": 0.8},
    "push_up":             {"drive": "elbow", "flexion_is_min": True,  "min_rep_s": 0.7},
    "bench_press":         {"drive": "elbow", "flexion_is_min": True,  "min_rep_s": 0.8},
    "shoulder_press":      {"drive": "elbow", "flexion_is_min": True,  "min_rep_s": 0.8},
    "squat":               {"drive": "knee",  "flexion_is_min": True,  "min_rep_s": 1.0},
    "deadlift":            {"drive": "hip",   "flexion_is_min": True,  "min_rep_s": 1.0},
    "romanian_deadlift":   {"drive": "hip",   "flexion_is_min": True,  "min_rep_s": 1.0},
    "lat_pulldown":        {"drive": "elbow", "flexion_is_min": True,  "min_rep_s": 0.8},
    "pull_up":             {"drive": "elbow", "flexion_is_min": True,  "min_rep_s": 0.8},
}
DEFAULT_CONFIG = {"drive": "elbow", "flexion_is_min": True, "min_rep_s": 0.8}


def config_for(exercise: str) -> dict:
    return EXERCISE_CONFIG.get(exercise, DEFAULT_CONFIG)


# --------------------------------------------------------------------------
# 3. Signal extraction
# --------------------------------------------------------------------------


def pick_side(df: pd.DataFrame) -> str:
    """
    Choose the more reliably visible body side.

    Mean confidence alone fails on side views: the occluded arm keeps a
    respectable score while its keypoints drift onto the torso. Geometric
    stability is the deciding factor when confidences are close, so the score
    subtracts the coefficient of variation of the arm segment lengths.
    """
    conf = {}
    for side in ("left", "right"):
        conf[side] = float(np.nanmean([
            df[f"{side}_{j}_c"].mean()
            for j in ("shoulder", "elbow", "wrist", "hip", "knee")
        ]))

    def score(side: str) -> float:
        return conf[side] - arm_instability(df, side)

    return "left" if score("left") >= score("right") else "right"


def compute_signals(df: pd.DataFrame, fps: float) -> Tuple[Dict[str, np.ndarray], str]:
    """All per-frame angle series for one video."""
    side = pick_side(df)
    p = {n: get_points(df, n) for n in tc.COCO_KEYPOINTS}

    sh, el, wr = p[f"{side}_shoulder"], p[f"{side}_elbow"], p[f"{side}_wrist"]
    hip, knee, ank = p[f"{side}_hip"], p[f"{side}_knee"], p[f"{side}_ankle"]
    mid_sh = midpoint(p["left_shoulder"], p["right_shoulder"])
    mid_hip = midpoint(p["left_hip"], p["right_hip"])

    raw = {
        # elbow flexion: shoulder - elbow - wrist. Small = arm curled up.
        "elbow": joint_angle(sh, el, wr),
        # shoulder swing: hip - shoulder - elbow. Should stay near constant
        # in a strict curl. Movement here means the athlete is cheating.
        "shoulder": joint_angle(hip, sh, el),
        # hip hinge: shoulder - hip - knee.
        "hip": joint_angle(mid_sh, hip, knee),
        # knee flexion: hip - knee - ankle.
        "knee": joint_angle(hip, knee, ank),
        # trunk lean off vertical. 0 = upright.
        "trunk": angle_to_vertical(mid_hip, mid_sh),
    }
    # Savitzky-Golay can overshoot at turning points. Clamping hid that as a
    # pile of fake values at exactly 180 deg, so out-of-range samples become
    # missing instead. Short gaps are refilled from neighbouring good frames.
    signals = {}
    for k, v in raw.items():
        sm = smooth(v, fps)
        finite = np.isfinite(sm)
        sm[finite & ((sm < 0.0) | (sm > 180.0))] = np.nan
        signals[k] = sm

    # Frontality proxy: shoulder width divided by torso length.
    # Near 0 means a pure side view, where 2D angles in the frontal plane
    # are unreliable. Stored per frame so it can be averaged per rep.
    sh_w = np.linalg.norm(p["left_shoulder"] - p["right_shoulder"], axis=-1)
    torso = np.linalg.norm(mid_sh - mid_hip, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        signals["frontality"] = np.where(torso > 1e-6, sh_w / torso, np.nan)

    signals["kp_conf"] = df[[f"{n}_c" for n in tc.COCO_KEYPOINTS]].to_numpy(dtype=float).mean(axis=1)
    return signals, side


# --------------------------------------------------------------------------
# 4. Repetition segmentation
# --------------------------------------------------------------------------


def detect_reps(
    angle: np.ndarray,
    fps: float,
    flexion_is_min: bool = True,
    prominence_frac: float = 0.35,
    min_rep_s: float = 0.8,
    min_range_deg: float = 25.0,
) -> List[Tuple[int, int, int]]:
    """
    Segment repetitions from the driving angle.

    Method: find prominent extrema in the smoothed signal. Each extremum is
    the peak of one repetition. Rep boundaries are the opposite extrema on
    either side. Prominence is set as a fraction of the athlete's own range
    of motion rather than a fixed degree value, so the same code works for
    a tall person with a long stroke and a short person with a small one.

    Prominence plays the role that hysteresis plays in a simple two state
    machine: a wobble of a few degrees cannot register as a repetition.

    Returns (start, peak, end) frame indices per rep.
    """
    a = pd.Series(angle, dtype=float).interpolate(limit_direction="both").to_numpy()
    if np.all(np.isnan(a)) or len(a) < max(5, int(fps)):
        return []

    lo, hi = np.nanpercentile(a, 5), np.nanpercentile(a, 95)
    rng = hi - lo
    if not np.isfinite(rng) or rng < min_range_deg:
        return []  # no meaningful movement, likely a static hold or bad tracking

    prom = max(8.0, prominence_frac * rng)
    dist = max(1, int(round(min_rep_s * fps)))
    signal = -a if flexion_is_min else a

    try:
        from scipy.signal import find_peaks
        peaks, _ = find_peaks(signal, prominence=prom, distance=dist)
    except Exception:
        return []

    reps: List[Tuple[int, int, int]] = []
    for i, pk in enumerate(peaks):
        left = 0 if i == 0 else int(peaks[i - 1])
        right = len(a) - 1 if i == len(peaks) - 1 else int(peaks[i + 1])
        seg_l = signal[left : pk + 1]
        seg_r = signal[pk : right + 1]
        if len(seg_l) == 0 or len(seg_r) == 0:
            continue
        start = left + int(np.argmin(seg_l))
        end = pk + int(np.argmin(seg_r))
        if end - start < dist // 2:
            continue
        reps.append((start, int(pk), end))
    return reps


# --------------------------------------------------------------------------
# 5. Per repetition metrics
# --------------------------------------------------------------------------


def _span(x: np.ndarray) -> float:
    """
    Robust range: p95 minus p5, not max minus min.

    A single frame where the pose model misplaces a joint used to define the
    whole repetition. Percentiles keep the measurement anchored on frames the
    detector actually agreed on.
    """
    x = x[np.isfinite(x)]
    if not x.size:
        return float("nan")
    if x.size < 5:
        return float(np.max(x) - np.min(x))
    return float(np.percentile(x, 95) - np.percentile(x, 5))


def rep_metrics(
    signals: Dict[str, np.ndarray],
    rep: Tuple[int, int, int],
    fps: float,
    drive: str,
) -> Dict[str, float]:
    """
    One row of evidence per repetition. These columns are what Stage 3
    turns into reference bands, and what the runtime system will later
    compare a live repetition against.
    """
    s, pk, e = rep
    sl = slice(s, e + 1)
    d_raw = signals[drive][sl]
    n_window = int(d_raw.size)
    d = d_raw[np.isfinite(d_raw)]
    if d.size == 0:
        return {}

    # Fraction of frames in this repetition where the driving joint was
    # genuinely tracked rather than filled in across a dropout. A repetition
    # rebuilt mostly from interpolation produces inflated range of motion,
    # which is the likely source of the 154 deg curl medians.
    valid_frac = d.size / n_window if n_window else 0.0
    if valid_frac < 0.6:
        return {}

    trunk = signals["trunk"][sl]
    shoulder = signals["shoulder"][sl]
    elbow = signals["elbow"][sl]
    hip = signals["hip"][sl]
    knee = signals["knee"][sl]

    dur = (e - s) / fps
    concentric = (pk - s) / fps
    eccentric = (e - pk) / fps

    # Angular velocity of the driving joint, degrees per second.
    dv = np.abs(np.diff(signals[drive][sl])) * fps
    dv = dv[np.isfinite(dv)]

    return {
        "start_frame": s,
        "peak_frame": pk,
        "end_frame": e,
        "duration_s": round(dur, 3),
        "concentric_s": round(concentric, 3),
        "eccentric_s": round(eccentric, 3),
        "tempo_ratio": round(concentric / eccentric, 3) if eccentric > 0 else np.nan,

        # Range of motion and extremes, all robust to single-frame pose noise.
        "rom_deg": round(_span(d), 2),
        "peak_flexion_deg": round(
            float(np.percentile(d, 5) if d.size >= 5 else np.min(d)), 2),
        "peak_extension_deg": round(
            float(np.percentile(d, 95) if d.size >= 5 else np.max(d)), 2),

        # Trunk control. For a strict curl this should stay small.
        "trunk_lean_mean_deg": round(float(np.nanmean(trunk)), 2),
        "trunk_lean_max_deg": round(float(np.nanmax(trunk)), 2),
        "trunk_lean_range_deg": round(_span(trunk), 2),

        # Shoulder swing: the classic curl cheat.
        "shoulder_swing_range_deg": round(_span(shoulder), 2),

        # Secondary joints, kept for exercises where they matter.
        "elbow_range_deg": round(_span(elbow), 2),
        "hip_range_deg": round(_span(hip), 2),
        "knee_range_deg": round(_span(knee), 2),

        "peak_velocity_dps": round(float(np.nanpercentile(dv, 95)), 2) if dv.size else np.nan,

        # Quality gates. Stage 3 uses these to exclude untrustworthy reps.
        "mean_kp_conf": round(float(np.nanmean(signals["kp_conf"][sl])), 4),
        "frontality": round(float(np.nanmedian(signals["frontality"][sl])), 4),
        "drive_valid_frac": round(float(valid_frac), 3),
    }


# --------------------------------------------------------------------------
# 6. Driver
# --------------------------------------------------------------------------


def kp_path_for(video_id: str, exercise: str) -> Path:
    return tc.keypoints_dir() / exercise / f"{video_id}.csv.gz"


def out_path_for(video_id: str, exercise: str) -> Path:
    return tc.metrics_dir() / exercise / f"{video_id}.csv.gz"


def process_one(video_id: str, exercise: str, kp_file: Path, out_path: Path) -> dict:
    meta = tc.read_marker(kp_file)
    fps = float(meta.get("fps", 30.0))
    df = pd.read_csv(kp_file)
    if df.empty:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame().to_csv(out_path, index=False, compression="gzip")
        return {"video_id": video_id, "n_reps": 0, "reason": "no detections"}

    signals, side = compute_signals(df, fps)
    cfg = config_for(exercise)
    reps = detect_reps(
        signals[cfg["drive"]], fps,
        flexion_is_min=cfg["flexion_is_min"],
        min_rep_s=cfg["min_rep_s"],
    )

    rows = []
    for i, rep in enumerate(reps, 1):
        m = rep_metrics(signals, rep, fps, cfg["drive"])
        if not m:
            continue
        m.update({
            "video_id": video_id,
            "exercise": exercise,
            "partition": meta.get("partition", "unknown"),
            "rep_index": i,
            "side": side,
            "fps": fps,
            "drive_joint": cfg["drive"],
            "detection_rate": meta.get("detection_rate", np.nan),
        })
        rows.append(m)

    out = pd.DataFrame(rows)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".partial")
    out.to_csv(tmp, index=False, compression="gzip")
    tmp.replace(out_path)

    return {
        "video_id": video_id,
        "exercise": exercise,
        "n_reps": len(rows),
        "side": side,
        "fps": fps,
        "drive_joint": cfg["drive"],
    }


def self_test() -> None:
    """Synthetic curl: elbow angle sweeps 160 -> 45 -> 160, five times."""
    fps, n_reps = 30.0, 5
    t = np.arange(0, n_reps * 2.0, 1 / fps)
    # start fully extended so all five flexion peaks fall inside the clip
    elbow = 102.5 + 57.5 * np.cos(2 * np.pi * t / 2.0)  # 45..160, period 2 s
    elbow += np.random.default_rng(0).normal(0, 0.8, elbow.size)  # tracking jitter

    sm = smooth(elbow, fps)
    reps = detect_reps(sm, fps, flexion_is_min=True, min_rep_s=0.8)
    print(f"synthetic reps expected={n_reps} detected={len(reps)}")
    assert len(reps) == n_reps, "rep counter is off"

    a = np.array([[0.0, 0.0]]);  b = np.array([[0.0, 1.0]]);  c = np.array([[1.0, 1.0]])
    ang = joint_angle(a, b, c)[0]
    print(f"right angle check = {ang:.2f} (expect 90.00)")
    assert abs(ang - 90.0) < 1e-6

    up = angle_to_vertical(np.array([[0.0, 10.0]]), np.array([[0.0, 0.0]]))[0]
    lean = angle_to_vertical(np.array([[0.0, 10.0]]), np.array([[10.0, 0.0]]))[0]
    print(f"trunk upright = {up:.2f} (expect 0.00), 45 deg lean = {lean:.2f} (expect 45.00)")
    assert abs(up) < 1e-6 and abs(lean - 45.0) < 1e-6

    signals = {k: np.full_like(sm, 5.0) for k in ("trunk", "shoulder", "hip", "knee", "frontality", "kp_conf")}
    signals["elbow"] = sm
    m = rep_metrics(signals, reps[1], fps, "elbow")
    print(f"rep 2 rom_deg = {m['rom_deg']} (expect about 115)")
    assert 100 < m["rom_deg"] < 125
    print("\nAll self tests passed.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exercises", nargs="*", default=None)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        self_test()
        return

    tc.ensure_dirs()
    wanted = {tc.slugify(e) for e in args.exercises} if args.exercises else None

    items = []
    for kp_file in sorted(tc.keypoints_dir().rglob("*.csv.gz")):
        exercise = kp_file.parent.name
        if wanted and exercise not in wanted:
            continue
        if not tc.is_done(kp_file):
            continue  # stage 1 never finished this one
        items.append((kp_file.name[: -len(".csv.gz")], exercise, kp_file))

    pending = [x for x in items if args.redo or not tc.is_done(out_path_for(x[0], x[1]))]
    print(f"{len(items)} videos with keypoints, {len(pending)} pending.")
    if args.status:
        return

    total_reps = 0
    for i, (video_id, exercise, kp_file) in enumerate(pending, 1):
        out_path = out_path_for(video_id, exercise)
        if args.redo:
            tc.clear_done(out_path)
        try:
            with tc.heartbeat("stage2", video_id):
                meta = process_one(video_id, exercise, kp_file, out_path)
                tc.mark_done(out_path, meta)
            total_reps += meta.get("n_reps", 0)
            print(f"[{i}/{len(pending)}] {video_id}  reps={meta.get('n_reps')}  side={meta.get('side')}")
        except KeyboardInterrupt:
            print("\nInterrupted. Completed videos are saved.")
            break
        except Exception as e:
            print(f"  [FAIL] {video_id}: {type(e).__name__}: {e}")
            continue

    print(f"\nStage 2 done. {total_reps} repetitions extracted this run.")
    print(f"Metrics in {tc.metrics_dir()}")


if __name__ == "__main__":
    main()