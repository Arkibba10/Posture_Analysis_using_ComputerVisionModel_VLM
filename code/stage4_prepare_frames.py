"""
stage4_prepare_frames.py
Build the exact input the VLM will see at runtime: a skeleton overlay frame
captured at a repetition peak, plus the computed angle context.

This matters. Benchmarking the VLM on random raw frames would prove nothing
about your system, because your system never sends it random raw frames.
It sends a trigger moment with numbers attached. So the benchmark uses the
same thing.

Output   : work/frames/<exercise>/<video_id>/rep<k>_raw.jpg
                                            /rep<k>_overlay.jpg
                                            /context.json  (+ .done marker)
Resumable: yes, per video.

Usage
-----
python stage4_prepare_frames.py --exercises "barbell biceps curl" --reps-per-video 2
python stage4_prepare_frames.py --videos-per-class 5
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

import thesis_common as tc

SKELETON_COLOR = (0, 220, 255)
JOINT_COLOR = (255, 90, 90)


def draw_skeleton(frame, kp_row: pd.Series, min_conf: float = 0.5):
    """Draw COCO-17 limbs and joints onto a copy of the frame."""
    import cv2

    img = frame.copy()
    pts = {}
    for i, name in enumerate(tc.COCO_KEYPOINTS):
        c = float(kp_row[f"{name}_c"])
        if c >= min_conf:
            pts[i] = (int(round(float(kp_row[f"{name}_x"]))),
                      int(round(float(kp_row[f"{name}_y"]))))

    for a, b in tc.COCO_SKELETON:
        if a in pts and b in pts:
            cv2.line(img, pts[a], pts[b], SKELETON_COLOR, 2, cv2.LINE_AA)
    for _, p in pts.items():
        cv2.circle(img, p, 4, JOINT_COLOR, -1, cv2.LINE_AA)
    return img


# Each label starts with the exact phrase validator.METRIC_PHRASES looks for,
# so the reference status travelling with the image is also enforceable.
BAND_LABELS = [
    ("rom_deg", "Elbow range of motion this repetition"),
    ("peak_flexion_deg", "Deepest flexion angle"),
    ("peak_extension_deg", "Fullest extension angle"),
    ("trunk_lean_mean_deg", "Mean trunk lean from vertical"),
    ("trunk_lean_max_deg", "Maximum trunk lean"),
    ("shoulder_swing_range_deg", "Shoulder swing range"),
]

STATUS_TEXT = {
    "within": "within the reference range",
    "above": "ABOVE the reference range",
    "below": "BELOW the reference range",
}


def load_bands(exercise_label: str) -> Dict:
    """
    The stage 3 acceptance bands for this exercise. They are the comparison
    standard: a measured value has no meaning to the VLM without them.
    """
    path = tc.bands_dir() / f"{tc.slugify(exercise_label)}_bands.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def band_status(value: float, band: Dict) -> str | None:
    if pd.isna(value) or band.get("insufficient_data"):
        return None
    lo, hi = float(band["p5"]), float(band["p95"])
    check = band.get("check", "two_sided")
    if check == "upper_only":
        return "above" if value > hi else "within"
    if check == "lower_only":
        return "below" if value < lo else "within"
    if value < lo:
        return "below"
    return "above" if value > hi else "within"


def context_text(exercise_label: str, rep: pd.Series, bands: Dict | None = None) -> str:
    """
    The compact numeric context that travels with the image.

    Every measured metric is stated against its stage 3 reference band, and the
    wording marks it within / ABOVE / BELOW that band. The model therefore sees
    a comparison standard rather than bare numbers, and the validator can read
    the same status back out of the string.
    """
    def g(key, unit="deg"):
        v = rep.get(key)
        return f"{float(v):.1f} {unit}" if pd.notna(v) else "unavailable"

    bands = bands or load_bands(exercise_label)
    metrics = bands.get("metrics", {})
    lines = [
        f"Exercise: {exercise_label}. "
        f"Repetition {int(rep['rep_index'])}, side analysed: {rep['side']}."
    ]
    if metrics:
        lines.append(
            f"Exercise reference: 5th to 95th percentile of "
            f"{bands.get('n_reps_accepted', '?')} accepted reference repetitions. "
            "Compare each measured value with its reference range below."
        )

    for key, label in BAND_LABELS:
        band = metrics.get(key, {})
        status = band_status(rep.get(key), band) if band else None
        if status:
            lines.append(
                f"{label}: {g(key)} — {STATUS_TEXT[status]} of "
                f"{float(band['p5']):.1f} to {float(band['p95']):.1f} deg."
            )
        elif key == "rom_deg":
            lines.append(f"{label}: {g(key)}.")
        elif key == "peak_flexion_deg":
            lines.append(f"{label}: {g(key)}.")
        elif key == "peak_extension_deg":
            lines.append(f"{label}: {g(key)}.")
        elif key == "trunk_lean_mean_deg":
            lines.append(f"{label}: {g(key)},")
        elif key == "trunk_lean_max_deg":
            lines.append(f"maximum {g(key)}.")
        elif key == "shoulder_swing_range_deg":
            lines.append(f"{label}: {g(key)}.")

    lines.append(f"Repetition duration: {g('duration_s', 's')}.")
    return " ".join(lines)


def process_one(video_id: str, exercise: str, reps: pd.DataFrame,
                out_dir: Path, reps_per_video: int, max_width: int) -> dict:
    import cv2

    kp_file = tc.keypoints_dir() / exercise / f"{video_id}.csv.gz"
    meta = tc.read_marker(kp_file)
    src = meta.get("source_path")
    if not src or not Path(src).exists():
        raise FileNotFoundError(f"source video missing for {video_id}: {src}")

    kp = pd.read_csv(kp_file).set_index("frame")

    # Pick the middle repetitions. The first is often a setup rep and the
    # last is often cut off by the end of the clip.
    reps = reps.sort_values("rep_index")
    if len(reps) > reps_per_video:
        mid = len(reps) // 2
        half = reps_per_video // 2
        reps = reps.iloc[max(0, mid - half): max(0, mid - half) + reps_per_video]

    cap = cv2.VideoCapture(src)
    out_dir.mkdir(parents=True, exist_ok=True)
    exercise_label = exercise.replace("_", " ")
    bands = load_bands(exercise_label)
    entries: List[Dict] = []

    for _, rep in reps.iterrows():
        peak = int(rep["peak_frame"])
        cap.set(cv2.CAP_PROP_POS_FRAMES, peak)
        ok, frame = cap.read()
        if not ok or frame is None:
            continue

        if frame.shape[1] > max_width:
            scale = max_width / frame.shape[1]
            frame = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        else:
            scale = 1.0

        if peak in kp.index:
            row = kp.loc[peak]
            if isinstance(row, pd.DataFrame):
                row = row.iloc[0]
            row = row.copy()
            if scale != 1.0:
                for name in tc.COCO_KEYPOINTS:
                    row[f"{name}_x"] = float(row[f"{name}_x"]) * scale
                    row[f"{name}_y"] = float(row[f"{name}_y"]) * scale
            overlay = draw_skeleton(frame, row)
        else:
            overlay = frame.copy()

        k = int(rep["rep_index"])
        raw_p = out_dir / f"rep{k}_raw.jpg"
        ov_p = out_dir / f"rep{k}_overlay.jpg"
        cv2.imwrite(str(raw_p), frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        cv2.imwrite(str(ov_p), overlay, [cv2.IMWRITE_JPEG_QUALITY, 90])

        entries.append({
            "rep_index": k,
            "peak_frame": peak,
            "raw": raw_p.name,
            "overlay": ov_p.name,
            "context": context_text(exercise_label, rep, bands),
            "metrics": {c: (None if pd.isna(rep[c]) else float(rep[c]))
                        for c in ("rom_deg", "peak_flexion_deg", "peak_extension_deg",
                                  "trunk_lean_mean_deg", "trunk_lean_max_deg",
                                  "shoulder_swing_range_deg", "duration_s")
                        if c in rep.index},
        })

    cap.release()

    ctx = {
        "video_id": video_id,
        "exercise": exercise,
        "exercise_label": exercise.replace("_", " "),
        "partition": meta.get("partition", "unknown"),
        "n_frames_written": len(entries),
        "entries": entries,
    }
    tmp = out_dir / "context.json.partial"
    tmp.write_text(json.dumps(ctx, indent=2))
    tmp.replace(out_dir / "context.json")
    return ctx


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exercises", nargs="*", default=None)
    ap.add_argument("--videos-per-class", type=int, default=5)
    ap.add_argument("--reps-per-video", type=int, default=2)
    ap.add_argument("--max-width", type=int, default=896,
                    help="downscale frames, keeps VLM token cost and upload size down")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()

    tc.ensure_dirs()

    frames = []
    for f in sorted(tc.metrics_dir().rglob("*.csv.gz")):
        if args.exercises and f.parent.name not in {tc.slugify(e) for e in args.exercises}:
            continue
        if not tc.is_done(f):
            continue
        try:
            df = pd.read_csv(f)
        except Exception:
            continue
        if not df.empty:
            frames.append(df)

    if not frames:
        print("No repetition metrics found. Run stage 2 first.")
        return
    all_reps = pd.concat(frames, ignore_index=True)

    # Deterministic subsample: videos with the most detected reps first,
    # so the benchmark set is the part of the data the pipeline handled well.
    chosen = []
    for exercise, grp in all_reps.groupby("exercise"):
        order = (grp.groupby("video_id")["rep_index"].count()
                 .sort_values(ascending=False).index.tolist())
        for vid in order[: args.videos_per_class]:
            chosen.append((vid, exercise, grp[grp["video_id"] == vid]))

    pending = [c for c in chosen
               if args.redo or not tc.is_done(tc.frames_dir() / c[1] / c[0] / "context.json")]
    print(f"{len(chosen)} videos selected, {len(pending)} pending.")
    if args.status:
        return

    for i, (video_id, exercise, reps) in enumerate(pending, 1):
        out_dir = tc.frames_dir() / exercise / video_id
        marker_target = out_dir / "context.json"
        if args.redo:
            tc.clear_done(marker_target)
        try:
            with tc.heartbeat("stage4", video_id):
                ctx = process_one(video_id, exercise, reps, out_dir,
                                  args.reps_per_video, args.max_width)
                tc.mark_done(marker_target, {"video_id": video_id,
                                             "exercise": exercise,
                                             "n_frames": ctx["n_frames_written"]})
            print(f"[{i}/{len(pending)}] {video_id}: {ctx['n_frames_written']} frames")
        except KeyboardInterrupt:
            print("\nInterrupted. Completed videos are saved.")
            break
        except Exception as e:
            print(f"  [FAIL] {video_id}: {type(e).__name__}: {e}")
            continue

    total = sum(1 for f in tc.frames_dir().rglob("context.json") if tc.is_done(f))
    print(f"\nStage 4 done. {total} videos have prepared frames in {tc.frames_dir()}")


if __name__ == "__main__":
    main()