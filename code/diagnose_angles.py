"""
diagnose_angles.py
Find out why the joint angles are wrong.

The symptom: barbell curl repetitions report a range of motion around 155
degrees, where the elbow can physically travel about 125. Extension piles up
at 180 (a perfectly straight arm) and flexion drops below 25 (the forearm
folded flat against the biceps). Neither is possible, so the angle series is
being corrupted somewhere between the keypoints and the metrics.

This script does not guess. It imports the pipeline's own functions, so it
diagnoses the code that actually runs, and prints the evidence for each of
the four plausible causes:

  1. wrong side chosen    pick_side takes one side for the whole video by
                          mean confidence. In a side view the far arm is
                          occluded by the torso, and its keypoints drift onto
                          the body, producing nonsense angles with
                          respectable confidence scores.

  2. wrist collapse       the wrist keypoint snapping toward the elbow or the
                          shoulder for a few frames. Three near-collinear
                          points give an angle near 180; a wrist landing near
                          the shoulder gives one near 0. Both extremes are
                          exactly what the metrics show.

  3. interpolation        smooth() fills gaps up to 0.25 s. Across a long
                          dropout the filled values are invention, and they
                          land at the extremes of the rep by construction,
                          because detect_reps picks extrema.

  4. filter overshoot     Savitzky-Golay can overshoot at turning points. The
                          clamp bounds it to [0,180], which hides the
                          overshoot as a pile at exactly 180 rather than
                          removing it.

Output: one PNG per video showing the raw and smoothed driving angle with
detected repetitions marked, plus a printed table of the evidence.

Usage
-----
python diagnose_angles.py --root E:\\G12\\G12\\study_run --exercise barbell_biceps_curl
python diagnose_angles.py --root ... --exercise barbell_biceps_curl --n-videos 8
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

import thesis_common as tc
from stage2_angles_reps import (
    MIN_KP_CONF, compute_signals, config_for, detect_reps, get_points,
    joint_angle, pick_side, smooth,
)

ARM = ("shoulder", "elbow", "wrist")


def side_confidences(df: pd.DataFrame) -> Dict[str, float]:
    out = {}
    for side in ("left", "right"):
        joints = ("shoulder", "elbow", "wrist", "hip", "knee")
        out[side] = float(np.nanmean([df[f"{side}_{j}_c"].mean() for j in joints]))
    return out


def raw_drive_angle(df: pd.DataFrame, side: str, drive: str) -> np.ndarray:
    """The driving angle before any smoothing, so overshoot is visible."""
    p = {n: get_points(df, n) for n in tc.COCO_KEYPOINTS}
    if drive == "elbow":
        a, b, c = p[f"{side}_shoulder"], p[f"{side}_elbow"], p[f"{side}_wrist"]
    elif drive == "knee":
        a, b, c = p[f"{side}_hip"], p[f"{side}_knee"], p[f"{side}_ankle"]
    else:
        mid_sh = (p["left_shoulder"] + p["right_shoulder"]) / 2.0
        a, b, c = mid_sh, p[f"{side}_hip"], p[f"{side}_knee"]
    return joint_angle(a, b, c)


def segment_lengths(df: pd.DataFrame, side: str) -> Dict[str, np.ndarray]:
    """
    Upper arm and forearm length per frame, divided by torso length.

    These should be roughly constant for a given person. If the forearm
    suddenly shortens, the wrist keypoint has collapsed toward the elbow,
    and the angle computed from it is meaningless however confident the
    detector was.
    """
    p = {n: get_points(df, n) for n in tc.COCO_KEYPOINTS}
    mid_sh = (p["left_shoulder"] + p["right_shoulder"]) / 2.0
    mid_hip = (p["left_hip"] + p["right_hip"]) / 2.0
    torso = np.linalg.norm(mid_sh - mid_hip, axis=-1)
    torso[~np.isfinite(torso) | (torso < 1e-6)] = np.nan
    upper = np.linalg.norm(p[f"{side}_shoulder"] - p[f"{side}_elbow"], axis=-1) / torso
    fore = np.linalg.norm(p[f"{side}_elbow"] - p[f"{side}_wrist"], axis=-1) / torso
    return {"upper_arm": upper, "forearm": fore}


def diagnose_one(kp_file: Path, exercise: str, out_dir: Path) -> Dict:
    meta = tc.read_marker(kp_file)
    fps = float(meta.get("fps", 30.0))
    df = pd.read_csv(kp_file)
    video_id = kp_file.name[: -len(".csv.gz")]
    if df.empty:
        return {"video_id": video_id, "note": "no detections"}

    cfg = config_for(exercise)
    drive = cfg["drive"]
    side = pick_side(df)
    confs = side_confidences(df)

    raw = raw_drive_angle(df, side, drive)
    sm_signals, _ = compute_signals(df, fps)
    sm = sm_signals[drive]
    reps = detect_reps(sm, fps, flexion_is_min=cfg["flexion_is_min"],
                       min_rep_s=cfg["min_rep_s"])

    n = len(df)
    valid = np.isfinite(raw)
    segs = segment_lengths(df, side)

    # How much of the series existed before smoothing filled it in.
    coverage = float(valid.mean()) if n else 0.0

    # Longest run of consecutive missing frames, in seconds. smooth() fills
    # up to 0.25 s; anything longer is interpolated across a real gap.
    gap = best = 0
    for v in valid:
        gap = 0 if v else gap + 1
        best = max(best, gap)
    longest_gap_s = best / fps

    # Overshoot: values the filter pushed past the physical range before the
    # clamp pinned them. Measured on the unclamped smoothed series.
    sm_unclamped = smooth(raw, fps)
    fin = np.isfinite(sm_unclamped)
    overshoot = float(((sm_unclamped[fin] > 180.0) | (sm_unclamped[fin] < 0.0)).mean()) \
        if fin.any() else 0.0

    # Segment stability. A forearm whose length swings wildly is a wrist that
    # is not being tracked, whatever its confidence says.
    def cv(x: np.ndarray) -> float:
        x = x[np.isfinite(x)]
        return float(np.std(x) / np.mean(x)) if x.size > 2 and np.mean(x) > 0 else np.nan

    rec = {
        "video_id": video_id,
        "n_frames": n,
        "fps": round(fps, 1),
        "side_used": side,
        "conf_left": round(confs["left"], 3),
        "conf_right": round(confs["right"], 3),
        "conf_gap": round(abs(confs["left"] - confs["right"]), 3),
        "arm_conf": round(float(np.nanmean(
            [df[f"{side}_{j}_c"].mean() for j in ARM])), 3),
        "angle_coverage": round(coverage, 3),
        "longest_gap_s": round(longest_gap_s, 2),
        "filter_overshoot_frac": round(overshoot, 3),
        "forearm_cv": round(cv(segs["forearm"]), 3),
        "upper_arm_cv": round(cv(segs["upper_arm"]), 3),
        "raw_min": round(float(np.nanmin(raw)), 1) if valid.any() else None,
        "raw_max": round(float(np.nanmax(raw)), 1) if valid.any() else None,
        "raw_range": round(float(np.nanmax(raw) - np.nanmin(raw)), 1) if valid.any() else None,
        "n_reps": len(reps),
    }

    plot_one(video_id, raw, sm, reps, segs, fps, out_dir / f"{video_id}.png", rec)
    return rec


def plot_one(video_id, raw, sm, reps, segs, fps, out_png, rec) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = np.arange(len(raw)) / fps
    fig, ax = plt.subplots(2, 1, figsize=(12, 6.5), sharex=True,
                           gridspec_kw={"height_ratios": [2, 1]})

    ax[0].plot(t, raw, color="#C44E52", lw=0.8, alpha=0.65, label="raw angle")
    ax[0].plot(t, sm, color="#4C72B0", lw=1.6, label="smoothed")
    ax[0].axhline(180, color="black", ls=":", lw=1)
    ax[0].axhline(0, color="black", ls=":", lw=1)
    for i, (s, pk, e) in enumerate(reps):
        ax[0].axvspan(s / fps, e / fps, color="#55A868", alpha=0.12)
        ax[0].axvline(pk / fps, color="#55A868", lw=1, alpha=0.6)
    missing = ~np.isfinite(raw)
    if missing.any():
        ax[0].scatter(t[missing], np.full(missing.sum(), -8), s=4,
                      color="#C44E52", label="keypoint missing")
    ax[0].set_ylim(-15, 195)
    ax[0].set_ylabel("driving joint angle (deg)")
    ax[0].set_title(
        f"{video_id}\nside={rec['side_used']} (L {rec['conf_left']} / "
        f"R {rec['conf_right']})   coverage={rec['angle_coverage']}   "
        f"raw range={rec['raw_range']}deg   reps={rec['n_reps']}", fontsize=9)
    ax[0].legend(fontsize=8, loc="lower right")
    ax[0].grid(alpha=0.25)

    ax[1].plot(t, segs["upper_arm"], color="#8172B2", lw=1, label="upper arm")
    ax[1].plot(t, segs["forearm"], color="#CCB974", lw=1, label="forearm")
    ax[1].set_ylabel("length / torso")
    ax[1].set_xlabel("time (s)")
    ax[1].set_title("Limb lengths. These should be nearly flat. "
                    "A dip means that keypoint collapsed.", fontsize=8)
    ax[1].legend(fontsize=8)
    ax[1].grid(alpha=0.25)

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=130)
    plt.close(fig)


def verdict(df: pd.DataFrame, exercise: str) -> List[str]:
    """Weigh the evidence and name the likely cause."""
    L: List[str] = []
    n = len(df)
    if n == 0:
        return ["No videos diagnosed."]

    ambiguous = int((df["conf_gap"] < 0.05).sum())
    low_arm = int((df["arm_conf"] < 0.6).sum())
    poor_cov = int((df["angle_coverage"] < 0.85).sum())
    long_gap = int((df["longest_gap_s"] > 0.25).sum())
    overshoot = int((df["filter_overshoot_frac"] > 0.01).sum())
    wobbly = int((df["forearm_cv"] > 0.25).sum())
    wide = int((df["raw_range"] > 140).sum())

    L.append(f"Videos diagnosed: {n}")
    L.append("")
    L.append(f"  raw range over 140 deg, before any smoothing : {wide}/{n}")
    L.append(f"  side choice near a coin flip (gap < 0.05)    : {ambiguous}/{n}")
    L.append(f"  mean arm keypoint confidence under 0.6       : {low_arm}/{n}")
    L.append(f"  angle present in under 85% of frames         : {poor_cov}/{n}")
    L.append(f"  longest dropout over 0.25 s (interpolated)   : {long_gap}/{n}")
    L.append(f"  forearm length varying by over 25%           : {wobbly}/{n}")
    L.append(f"  filter pushed past [0,180] before clamping   : {overshoot}/{n}")
    L.append("")

    if wide > n * 0.5:
        L.append("The excessive range is present in the RAW angle, before "
                 "smoothing. So the filter is not the cause: the keypoints "
                 "themselves are placed wrongly.")
    else:
        L.append("The raw angle range is plausible, so the corruption is "
                 "introduced after it: by the filter or by interpolation.")

    if wobbly > n * 0.3:
        L.append("Forearm length is unstable across frames, which means the "
                 "wrist keypoint is collapsing or jumping. That is enough on "
                 "its own to produce both extremes. Likely cause: the bar or "
                 "the body occludes the hand.")
    if ambiguous > n * 0.3:
        L.append("Side selection is close to arbitrary on many clips. In a "
                 "side view the far arm is occluded and its keypoints drift "
                 "onto the torso while keeping a respectable confidence, so "
                 "mean confidence is the wrong way to choose.")
    if long_gap > n * 0.3:
        L.append("Long tracking dropouts are being interpolated across. The "
                 "filled values are invention, and detect_reps selects "
                 "extrema, so they are preferentially chosen as rep peaks.")
    if overshoot > n * 0.3:
        L.append("The filter overshoots past the physical range on many "
                 "clips. The clamp hides this as a pile at exactly 180 "
                 "rather than removing it.")
    if max(wobbly, ambiguous, long_gap, overshoot) <= n * 0.3 and wide > n * 0.5:
        L.append("None of the usual suspects dominates. Open two or three of "
                 "the PNGs and look at the shape of the series directly.")
    return L


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True,
                    help="project root holding work/keypoints")
    ap.add_argument("--exercise", default="barbell_biceps_curl")
    ap.add_argument("--n-videos", type=int, default=6)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    root = Path(args.root)
    kp_dir = root / "work" / "keypoints" / args.exercise
    if not kp_dir.exists():
        raise SystemExit(f"No keypoints at {kp_dir}")

    files = [f for f in sorted(kp_dir.glob("*.csv.gz"))
             if f.with_name(f.name + ".done").exists()]
    if not files:
        raise SystemExit(f"No finished keypoint files in {kp_dir}")
    files = files[: args.n_videos]

    out_dir = Path(args.out) if args.out else root / "work" / "diagnostics" / args.exercise
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Diagnosing {len(files)} {args.exercise} videos from {kp_dir}\n")
    rows = []
    for f in files:
        try:
            rec = diagnose_one(f, args.exercise, out_dir)
            rows.append(rec)
            print(f"  {rec['video_id'][:46]:<46} side={rec.get('side_used')} "
                  f"cov={rec.get('angle_coverage')} "
                  f"raw_range={rec.get('raw_range')} "
                  f"reps={rec.get('n_reps')}")
        except Exception as e:
            print(f"  [FAIL] {f.name}: {type(e).__name__}: {e}")

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "diagnosis.csv", index=False)

    print("\n" + "=" * 66)
    lines = verdict(df, args.exercise)
    for l in lines:
        print(l)
    print("=" * 66)
    (out_dir / "verdict.txt").write_text("\n".join(lines))
    print(f"\nPlots and tables in {out_dir}")
    print("Open two or three PNGs. The top panel is the angle over time, the "
          "bottom one limb lengths. A healthy curl oscillates smoothly "
          "between about 45 and 160 degrees with flat limb lengths.")


if __name__ == "__main__":
    main()
