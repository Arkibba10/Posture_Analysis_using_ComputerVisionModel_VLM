"""
bench_pose_agreement.py
Track B of the pose model comparison: how the models behave on YOUR data,
where there is no ground truth to score against.

Three metrics, none of which need annotations:

  detection_rate   fraction of frames where a person was found at all.
                   Gym footage has occlusion, racks, mirrors and odd angles,
                   so this differs from COCO and is worth reporting.

  jitter           frame to frame acceleration of each keypoint, normalised by
                   torso length so body size and camera distance cancel out.
                   High jitter means the skeleton vibrates between frames, which
                   propagates straight into your joint angles and can invent
                   repetitions that never happened. Lower is better.

  agreement        PCK against a reference model: the fraction of keypoints that
                   two models place within 0.2 torso lengths of each other.
                   This is not accuracy. Two models can agree and both be wrong.
                   It tells you whether swapping models changes what you measure.

Output   : work/pose_bench/agreement/<model>/<exercise>/<video_id>.csv.gz
           work/pose_bench/agreement_table.csv, agreement_table.md
Resumable: yes, per model per video.

Usage
-----
python bench_pose_agreement.py --models yolo11n-pose yolo11m-pose --videos-per-class 3
python bench_pose_agreement.py --reference yolo11l-pose --report
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

import thesis_common as tc
from thesis_common import KP

TORSO_FLOOR = 1e-6
PCK_THRESH = 0.2


def bench_dir() -> Path:
    return tc.work() / "pose_bench" / "agreement"


def out_path_for(model: str, exercise: str, video_id: str) -> Path:
    return bench_dir() / model / exercise / f"{video_id}.csv.gz"


def extract(model, video: dict, imgsz: int) -> pd.DataFrame:
    """Same extraction as stage 1, kept local so the two never drift apart."""
    rows = []
    results = model.predict(source=video["path"], stream=True, verbose=False,
                            imgsz=imgsz, device=0, conf=0.25, half=True)
    for frame_idx, res in enumerate(results):
        kps = getattr(res, "keypoints", None)
        boxes = getattr(res, "boxes", None)
        if kps is None or kps.data is None or len(kps.data) == 0:
            rows.append([frame_idx, 0.0] + [np.nan] * 51)
            continue
        data = kps.data.cpu().numpy()
        if data.shape[0] > 1 and boxes is not None and boxes.conf is not None:
            best = int(np.argmax(boxes.conf.cpu().numpy()))
        else:
            best = int(np.argmax(data[:, :, 2].mean(axis=1)))
        person = data[best]
        det = (float(boxes.conf.cpu().numpy()[best])
               if boxes is not None and boxes.conf is not None
               and len(boxes.conf) > best else float(person[:, 2].mean()))
        row = [frame_idx, round(det, 4)]
        for k in range(17):
            row += [round(float(person[k, 0]), 2),
                    round(float(person[k, 1]), 2),
                    round(float(person[k, 2]), 4)]
        rows.append(row)
    return pd.DataFrame(rows, columns=tc.keypoint_columns())


def torso_length(df: pd.DataFrame) -> np.ndarray:
    """Scale reference so pixel distances become body-relative."""
    def mid(a: str, b: str) -> np.ndarray:
        pa = df[[f"{a}_x", f"{a}_y"]].to_numpy(float)
        pb = df[[f"{b}_x", f"{b}_y"]].to_numpy(float)
        return (pa + pb) / 2.0

    t = np.linalg.norm(mid("left_shoulder", "right_shoulder")
                       - mid("left_hip", "right_hip"), axis=-1)
    t[~np.isfinite(t) | (t < TORSO_FLOOR)] = np.nan
    return t


def compute_jitter(df: pd.DataFrame, min_conf: float = 0.5) -> float:
    """
    Mean normalised second difference of keypoint position.
    A steady limb moving smoothly has low acceleration; a flickering
    detection has high acceleration even when the athlete is still.
    """
    torso = torso_length(df)
    vals = []
    for name in tc.COCO_KEYPOINTS:
        xy = df[[f"{name}_x", f"{name}_y"]].to_numpy(float)
        conf = df[f"{name}_c"].to_numpy(float)
        xy[conf < min_conf] = np.nan
        if len(xy) < 3:
            continue
        accel = np.linalg.norm(xy[2:] - 2 * xy[1:-1] + xy[:-2], axis=-1)
        norm = accel / torso[1:-1]
        vals.append(norm[np.isfinite(norm)])
    if not vals:
        return float("nan")
    allv = np.concatenate(vals)
    return float(np.nanmean(allv)) if allv.size else float("nan")


def compute_pck(df_a: pd.DataFrame, df_b: pd.DataFrame,
                min_conf: float = 0.5, thresh: float = PCK_THRESH) -> Dict:
    """Fraction of keypoints the two models place within `thresh` torso lengths."""
    n = min(len(df_a), len(df_b))
    if n == 0:
        return {"pck": float("nan"), "mean_norm_dist": float("nan"), "n_compared": 0}
    a, b = df_a.iloc[:n], df_b.iloc[:n]
    torso = np.nanmean([torso_length(a), torso_length(b)], axis=0)

    dists = []
    for name in tc.COCO_KEYPOINTS:
        pa = a[[f"{name}_x", f"{name}_y"]].to_numpy(float)
        pb = b[[f"{name}_x", f"{name}_y"]].to_numpy(float)
        ca = a[f"{name}_c"].to_numpy(float)
        cb = b[f"{name}_c"].to_numpy(float)
        ok = (ca >= min_conf) & (cb >= min_conf)
        d = np.linalg.norm(pa - pb, axis=-1) / torso
        d[~ok] = np.nan
        dists.append(d)

    allv = np.concatenate(dists)
    allv = allv[np.isfinite(allv)]
    if allv.size == 0:
        return {"pck": float("nan"), "mean_norm_dist": float("nan"), "n_compared": 0}
    return {
        "pck": round(float((allv < thresh).mean()), 4),
        "mean_norm_dist": round(float(allv.mean()), 4),
        "n_compared": int(allv.size),
    }


def summarise(df: pd.DataFrame) -> Dict:
    detected = df["det_conf"].to_numpy(float) > 0
    conf_cols = [f"{n}_c" for n in tc.COCO_KEYPOINTS]
    return {
        "n_frames": int(len(df)),
        "detection_rate": round(float(detected.mean()), 4) if len(df) else 0.0,
        "mean_kp_conf": round(float(np.nanmean(df[conf_cols].to_numpy(float))), 4),
        "jitter": round(compute_jitter(df), 4),
    }


def build_report(reference: Optional[str]) -> None:
    models = sorted(p.name for p in bench_dir().glob("*") if p.is_dir())
    if not models:
        print("Nothing extracted yet.")
        return
    if reference is None:
        reference = models[-1]
    print(f"Reference model for agreement: {reference}\n")

    rows = []
    for model in models:
        per_video = []
        for f in (bench_dir() / model).rglob("*.csv.gz"):
            if not tc.is_done(f):
                continue
            meta = tc.read_marker(f)
            rec = {"model": model, "video_id": f.name[: -len(".csv.gz")]}
            rec.update({k: meta.get(k) for k in
                        ("detection_rate", "mean_kp_conf", "jitter", "n_frames")})
            if model != reference:
                ref_f = bench_dir() / reference / f.parent.name / f.name
                if tc.is_done(ref_f):
                    rec.update(compute_pck(pd.read_csv(f), pd.read_csv(ref_f)))
            per_video.append(rec)
        if not per_video:
            continue
        d = pd.DataFrame(per_video)
        rows.append({
            "model": model,
            "n_videos": len(d),
            "detection_rate": round(float(d["detection_rate"].mean()), 4),
            "mean_kp_conf": round(float(d["mean_kp_conf"].mean()), 4),
            "jitter": round(float(d["jitter"].mean()), 4),
            "pck_vs_ref": (round(float(d["pck"].mean()), 4)
                           if "pck" in d and d["pck"].notna().any() else None),
        })

    df = pd.DataFrame(rows)
    out_csv = tc.work() / "pose_bench" / "agreement_table.csv"
    df.to_csv(out_csv, index=False)

    lines = ["# Pose model behaviour on the gym dataset", "",
             "The gym dataset has no keypoint annotations, so these are not "
             "accuracy measures. They describe how each model behaves on the "
             "footage this project actually uses.", "",
             f"Agreement is measured against **{reference}**. PCK is the fraction "
             "of keypoints placed within 0.2 torso lengths of the reference. "
             "Two models can agree and both be wrong, so read this as stability "
             "under model choice, not correctness.", "",
             "Jitter is mean keypoint acceleration normalised by torso length. "
             "It matters here because jitter propagates into joint angles and "
             "can create repetitions that did not happen. Lower is better.", "",
             "| Model | Videos | Detection rate | Mean kp conf | Jitter | PCK vs reference |",
             "|---|---:|---:|---:|---:|---:|"]
    for _, r in df.iterrows():
        lines.append(f"| {r['model']} | {r['n_videos']} | {r['detection_rate']} | "
                     f"{r['mean_kp_conf']} | {r['jitter']} | "
                     f"{r['pck_vs_ref'] if r['pck_vs_ref'] is not None else 'reference'} |")
    (tc.work() / "pose_bench" / "agreement_table.md").write_text("\n".join(lines))

    print(df.to_string(index=False))
    print(f"\nWritten to {out_csv} and agreement_table.md")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*",
                    default=["yolov8n-pose", "yolo11n-pose", "yolo11m-pose", "yolo11l-pose"])
    ap.add_argument("--videos-per-class", type=int, default=3)
    ap.add_argument("--exercises", nargs="*", default=None)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--reference", default=None,
                    help="model to measure agreement against, defaults to the last one")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()

    tc.ensure_dirs()
    bench_dir().mkdir(parents=True, exist_ok=True)

    if args.report:
        build_report(args.reference)
        return

    videos = tc.select_videos(tc.discover_videos(), args.exercises,
                              args.videos_per_class)
    if not videos:
        print("No videos found. Check THESIS_DATA.")
        return
    print(f"{len(videos)} videos x {len(args.models)} models "
          f"= {len(videos) * len(args.models)} extractions.\n")

    from ultralytics import YOLO

    for model_name in args.models:
        pending = [v for v in videos
                   if args.redo or not tc.is_done(
                       out_path_for(model_name, v["exercise"], v["video_id"]))]
        print(f"{model_name}: {len(pending)} pending")
        if not pending:
            continue
        model = YOLO(f"{model_name}.pt")

        for i, video in enumerate(pending, 1):
            out_p = out_path_for(model_name, video["exercise"], video["video_id"])
            out_p.parent.mkdir(parents=True, exist_ok=True)
            if args.redo:
                tc.clear_done(out_p)
            try:
                with tc.heartbeat(f"agree_{model_name}", video["video_id"]):
                    df = extract(model, video, args.imgsz)
                    tmp = out_p.with_name(out_p.name + ".partial")
                    df.to_csv(tmp, index=False, compression="gzip")
                    tmp.replace(out_p)
                    meta = summarise(df)
                    meta.update({"model": model_name,
                                 "video_id": video["video_id"],
                                 "exercise": video["exercise"],
                                 "source_path": video["path"]})
                    tc.mark_done(out_p, meta)
                if i % 10 == 0 or i == len(pending):
                    print(f"  [{i}/{len(pending)}] det={meta['detection_rate']} "
                          f"jitter={meta['jitter']}")
            except KeyboardInterrupt:
                print("\nInterrupted. Completed videos are saved.")
                return
            except Exception as e:
                print(f"  [FAIL] {video['video_id']}: {type(e).__name__}: {e}")
                continue

    print()
    build_report(args.reference)


if __name__ == "__main__":
    main()