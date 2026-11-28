"""
bench_downstream.py
The benchmark that actually answers your supervisor's question.

COCO mAP tells you which pose model is better in general. It does not tell you
whether that difference survives into YOUR system. This script runs the same
biomechanical layer on each model's keypoints and compares what comes out:
repetition counts, joint angle distributions, and the reference bands
themselves.

Three possible outcomes, all publishable:

  Bands barely move       -> the cheap fast model is sufficient, and you can
                             say so with evidence. This is a real result and
                             it justifies a smartphone deployment target.

  Bands move a lot        -> pose model choice is a design constraint on your
                             thresholds, which must then be derived with the
                             same model used at runtime. Also a real result,
                             and an important one.

  Rep counts disagree     -> the weaker model is inventing or missing
                             repetitions. That is a correctness failure, not a
                             precision difference, and it rules the model out.

Requires bench_pose_agreement.py to have run first, since it reads the
keypoints that script extracted.

Output   : work/pose_bench/downstream/<model>_reps.csv
           work/pose_bench/downstream_table.csv, downstream_table.md

Usage
-----
python bench_downstream.py
python bench_downstream.py --reference yolo11l-pose
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

import thesis_common as tc
# The biomechanics live in one place only. Importing them here guarantees the
# benchmark measures the same maths the pipeline uses.
from stage2_angles_reps import compute_signals, config_for, detect_reps, rep_metrics
# Bands must be built the same way stage 3 builds them, or this compares
# ungated bands against gated ones and the shifts are meaningless.
from stage3_reference_bands import apply_quality_gates

BAND_METRICS = ["rom_deg", "peak_flexion_deg", "peak_extension_deg",
                "trunk_lean_mean_deg", "shoulder_swing_range_deg"]


def agree_dir() -> Path:
    return tc.work() / "pose_bench" / "agreement"


def down_dir() -> Path:
    return tc.work() / "pose_bench" / "downstream"


def reps_for_model(model: str) -> pd.DataFrame:
    rows = []
    for f in (agree_dir() / model).rglob("*.csv.gz"):
        if not tc.is_done(f):
            continue
        meta = tc.read_marker(f)
        exercise = f.parent.name
        video_id = f.name[: -len(".csv.gz")]
        try:
            df = pd.read_csv(f)
        except Exception:
            continue
        if df.empty:
            continue

        fps = float(meta.get("fps", 30.0))
        signals, side = compute_signals(df, fps)
        cfg = config_for(exercise)
        reps = detect_reps(signals[cfg["drive"]], fps,
                           flexion_is_min=cfg["flexion_is_min"],
                           min_rep_s=cfg["min_rep_s"])
        for i, rep in enumerate(reps, 1):
            m = rep_metrics(signals, rep, fps, cfg["drive"])
            if not m:
                continue
            m.update({"model": model, "video_id": video_id,
                      "exercise": exercise, "rep_index": i, "side": side})
            rows.append(m)
    return pd.DataFrame(rows)


def band_for(series: pd.Series) -> Dict:
    x = pd.to_numeric(series, errors="coerce").dropna()
    if len(x) < 5:
        return {"p5": None, "p95": None, "median": None, "n": int(len(x))}
    return {"p5": round(float(np.percentile(x, 5)), 2),
            "p95": round(float(np.percentile(x, 95)), 2),
            "median": round(float(np.percentile(x, 50)), 2),
            "n": int(len(x))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", default=None)
    ap.add_argument("--exercise", default=None,
                    help="restrict band comparison to one exercise")
    args = ap.parse_args()

    tc.ensure_dirs()
    down_dir().mkdir(parents=True, exist_ok=True)

    models = sorted(p.name for p in agree_dir().glob("*") if p.is_dir())
    if not models:
        print("No extracted keypoints. Run bench_pose_agreement.py first.")
        return
    reference = args.reference or models[-1]

    per_model: Dict[str, pd.DataFrame] = {}
    for model in models:
        df = reps_for_model(model)
        if df.empty:
            print(f"[skip] {model}: no repetitions detected")
            continue
        df.to_csv(down_dir() / f"{model}_reps.csv", index=False)
        per_model[model] = df
        print(f"{model}: {len(df)} reps across {df['video_id'].nunique()} videos")

    if reference not in per_model:
        reference = next(iter(per_model))
    print(f"\nReference: {reference}\n")

    # --- repetition count agreement, per video -----------------------------
    ref_counts = (per_model[reference].groupby("video_id")["rep_index"]
                  .max().rename("ref"))
    summary = []
    for model, df in per_model.items():
        counts = df.groupby("video_id")["rep_index"].max().rename("this")
        joined = pd.concat([ref_counts, counts], axis=1).dropna()
        exact = float((joined["this"] == joined["ref"]).mean()) if len(joined) else np.nan
        mad = float((joined["this"] - joined["ref"]).abs().mean()) if len(joined) else np.nan
        summary.append({
            "model": model,
            "n_reps": len(df),
            "n_videos": df["video_id"].nunique(),
            "rep_count_exact_match": round(exact, 4),
            "rep_count_mean_abs_diff": round(mad, 3),
        })

    s = pd.DataFrame(summary)
    s.to_csv(tc.work() / "pose_bench" / "downstream_table.csv", index=False)
    print(s.to_string(index=False))

    # --- band shift, per metric --------------------------------------------
    ex = args.exercise or (per_model[reference]["exercise"]
                           .value_counts().index[0])
    print(f"\nBand comparison for: {ex}\n")

    def gated(frame: pd.DataFrame) -> pd.DataFrame:
        """
        Select one exercise and apply the same quality gates stage 3 uses,
        plus the tracking-coverage gate. Without this, repetitions rebuilt
        mostly from interpolated frames inflate range of motion and pull the
        band edges apart for reasons that have nothing to do with the model.

        Note `.query("exercise == @ex")` is deliberately avoided: a dict or
        function scope cannot resolve @ex, which is what crashed the earlier
        version of this script.
        """
        sub = frame[frame["exercise"] == ex].copy()
        if sub.empty:
            return sub
        sub = apply_quality_gates(sub, 0.55, 0.30, 1.40)
        if "drive_valid_frac" in sub.columns:
            sub = sub[sub["drive_valid_frac"] >= 0.6]
        return sub

    band_rows = []
    ref_sub = gated(per_model[reference])
    ref_bands = {m: band_for(ref_sub[m])
                 for m in BAND_METRICS
                 if m in ref_sub.columns}

    for model, df in per_model.items():
        sub = gated(df)
        for m in BAND_METRICS:
            if m not in sub.columns:
                continue
            b = band_for(sub[m])
            rb = ref_bands.get(m, {})
            shift = (None if b["p5"] is None or rb.get("p5") is None
                     else round(abs(b["p5"] - rb["p5"]) + abs(b["p95"] - rb["p95"]), 2))
            band_rows.append({"model": model, "metric": m, "n": b["n"],
                              "p5": b["p5"], "median": b["median"], "p95": b["p95"],
                              "total_edge_shift_vs_ref_deg": shift})

    bands_df = pd.DataFrame(band_rows)
    print(bands_df.to_string(index=False))

    lines = ["# Downstream impact of pose model choice", "",
             "Every model's keypoints were passed through the identical "
             "biomechanical layer. Differences below are caused by the pose "
             "model alone.", "",
             "## Repetition count agreement", "",
             f"Reference model: **{reference}**. Exact match is the fraction of "
             "videos where this model counted the same number of repetitions as "
             "the reference.", "",
             "| Model | Reps | Videos | Exact rep-count match | Mean abs difference |",
             "|---|---:|---:|---:|---:|"]
    for _, r in s.iterrows():
        lines.append(f"| {r['model']} | {r['n_reps']} | {r['n_videos']} | "
                     f"{r['rep_count_exact_match']} | {r['rep_count_mean_abs_diff']} |")

    lines += ["", f"## Reference band shift ({ex})", "",
              "Bands are built with the same quality gates stage 3 applies "
              "(keypoint confidence, viewpoint, repetition duration, minimum "
              "range) plus a tracking-coverage gate that drops repetitions "
              "reconstructed mostly from interpolated frames. The n column is "
              "therefore lower than the raw repetition count above, and the "
              "difference is itself informative.", "",
              "Total edge shift is |delta p5| + |delta p95| against the "
              "reference model, in degrees. A small shift means the thresholds "
              "are robust to model choice. A large shift means bands must be "
              "derived with the same model used at runtime.", "",
              "| Model | Metric | n | p5 | Median | p95 | Total edge shift (deg) |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for _, r in bands_df.iterrows():
        lines.append(f"| {r['model']} | {r['metric']} | {r['n']} | {r['p5']} | "
                     f"{r['median']} | {r['p95']} | "
                     f"{r['total_edge_shift_vs_ref_deg']} |")

    (tc.work() / "pose_bench" / "downstream_table.md").write_text("\n".join(lines))
    print(f"\nWritten to {tc.work() / 'pose_bench' / 'downstream_table.md'}")


if __name__ == "__main__":
    main()