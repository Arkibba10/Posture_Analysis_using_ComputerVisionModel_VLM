"""
stage3_reference_bands.py
Derive the form thresholds from the data instead of guessing them.

Rationale for the defense
-------------------------
The dataset labels exercise type, not form quality. Its videos are
performances by competent practitioners. So rather than treating them as
labelled good form (which would be an unverifiable claim), we treat them as
a reference population and MEASURE what competent execution looks like.

For each metric of each exercise we report the 5th, 50th and 95th percentile
across all accepted repetitions, plus mean and standard deviation. The
acceptance band is [p5, p95]. A live repetition outside the band on a given
metric is flagged, and the flag names the metric, which is what the VLM is
then asked to explain in plain language.

This makes every threshold traceable to a number a reader can recompute,
and it gives the next phase a falsifiable test: the incorrect-form videos
you record yourself should land outside the bands. If they do not, the band
is wrong and must be revised. That is a result either way.

Output   : work/bands/<exercise>_bands.json, _reps.csv, _hist.png, _report.md
Resumable: this stage is cheap and always recomputes from stage 2 output.

Usage
-----
python stage3_reference_bands.py --exercises "barbell biceps curl"
python stage3_reference_bands.py --min-frontality 0.30 --min-conf 0.55
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

import thesis_common as tc

# Metrics that define form. Add to this list as you extend to more exercises.
BAND_METRICS = [
    "rom_deg",
    "peak_flexion_deg",
    "peak_extension_deg",
    "trunk_lean_mean_deg",
    "trunk_lean_max_deg",
    "trunk_lean_range_deg",
    "shoulder_swing_range_deg",
    "duration_s",
    "tempo_ratio",
    "peak_velocity_dps",
]

# Metrics where only the upper side is a fault (leaning too much is bad,
# leaning too little is not). Recorded so the runtime check is one sided.
UPPER_BOUND_ONLY = {
    "trunk_lean_mean_deg",
    "trunk_lean_max_deg",
    "trunk_lean_range_deg",
    "shoulder_swing_range_deg",
    "peak_velocity_dps",
}
LOWER_BOUND_ONLY = {"rom_deg"}  # too little range is a fault, extra range is not


def load_reps(exercises: List[str] | None) -> pd.DataFrame:
    frames = []
    for f in sorted(tc.metrics_dir().rglob("*.csv.gz")):
        if exercises and f.parent.name not in {tc.slugify(e) for e in exercises}:
            continue
        if not tc.is_done(f):
            continue
        try:
            df = pd.read_csv(f)
        except Exception:
            continue
        if not df.empty:
            frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def apply_quality_gates(
    df: pd.DataFrame, min_conf: float, min_frontality: float, max_frontality: float
) -> pd.DataFrame:
    """
    Exclude repetitions the pose model could not see properly. Reporting how
    many were dropped and why is part of the method, not something to hide.
    """
    n0 = len(df)
    reasons: Dict[str, int] = {}

    def drop(mask: pd.Series, label: str) -> pd.DataFrame:
        nonlocal df
        removed = int((~mask).sum())
        if removed:
            reasons[label] = removed
        return df[mask]

    df = drop(df["mean_kp_conf"] >= min_conf, f"mean_kp_conf < {min_conf}")
    df = drop(df["frontality"].between(min_frontality, max_frontality), "viewpoint out of range")
    df = drop(df["duration_s"].between(0.4, 12.0), "implausible rep duration")
    df = drop(df["rom_deg"] > 20.0, "range of motion under 20 deg")
    df.attrs["gate_reasons"] = reasons
    df.attrs["n_before_gates"] = n0
    return df


def robust_band(x: pd.Series) -> dict:
    x = pd.to_numeric(x, errors="coerce").dropna()
    if len(x) < 5:
        return {"n": int(len(x)), "insufficient_data": True}
    return {
        "n": int(len(x)),
        "p5": round(float(np.percentile(x, 5)), 2),
        "p25": round(float(np.percentile(x, 25)), 2),
        "median": round(float(np.percentile(x, 50)), 2),
        "p75": round(float(np.percentile(x, 75)), 2),
        "p95": round(float(np.percentile(x, 95)), 2),
        "mean": round(float(x.mean()), 2),
        "sd": round(float(x.std(ddof=1)), 2),
        "min": round(float(x.min()), 2),
        "max": round(float(x.max()), 2),
    }


def build_bands(df: pd.DataFrame, exercise: str) -> dict:
    bands = {}
    for m in BAND_METRICS:
        if m not in df.columns:
            continue
        b = robust_band(df[m])
        if m in UPPER_BOUND_ONLY:
            b["check"] = "upper_only"
        elif m in LOWER_BOUND_ONLY:
            b["check"] = "lower_only"
        else:
            b["check"] = "two_sided"
        bands[m] = b
    return {
        "exercise": exercise,
        "n_reps_accepted": int(len(df)),
        "n_videos": int(df["video_id"].nunique()),
        "n_reps_before_gates": int(df.attrs.get("n_before_gates", len(df))),
        "gate_reasons": df.attrs.get("gate_reasons", {}),
        "band_definition": "acceptance interval = [p5, p95] of the reference population",
        "metrics": bands,
    }


def plot_histograms(df: pd.DataFrame, bands: dict, out_png: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    metrics = [m for m in BAND_METRICS if m in df.columns and not bands["metrics"].get(m, {}).get("insufficient_data")]
    if not metrics:
        return
    ncol = 3
    nrow = int(np.ceil(len(metrics) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(4.2 * ncol, 3.0 * nrow))
    axes = np.atleast_1d(axes).ravel()

    for ax, m in zip(axes, metrics):
        x = pd.to_numeric(df[m], errors="coerce").dropna()
        ax.hist(x, bins=30, color="#4C72B0", alpha=0.85, edgecolor="white", linewidth=0.4)
        b = bands["metrics"][m]
        ax.axvline(b["p5"], color="#C44E52", ls="--", lw=1.2)
        ax.axvline(b["p95"], color="#C44E52", ls="--", lw=1.2)
        ax.axvline(b["median"], color="#55A868", lw=1.5)
        ax.set_title(f"{m}\np5={b['p5']}  med={b['median']}  p95={b['p95']}", fontsize=9)
        ax.tick_params(labelsize=8)

    for ax in axes[len(metrics):]:
        ax.axis("off")

    fig.suptitle(
        f"{bands['exercise']}: reference distributions "
        f"({bands['n_reps_accepted']} reps from {bands['n_videos']} videos)",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def write_report(bands: dict, out_md: Path) -> None:
    """A short markdown summary you can paste straight into a slide or chapter."""
    lines = [
        f"# Reference bands: {bands['exercise']}",
        "",
        f"Accepted repetitions: **{bands['n_reps_accepted']}** "
        f"from **{bands['n_videos']}** videos "
        f"(before quality gates: {bands['n_reps_before_gates']}).",
        "",
        "Repetitions removed by quality gate:",
    ]
    if bands["gate_reasons"]:
        for k, v in bands["gate_reasons"].items():
            lines.append(f"- {k}: {v}")
    else:
        lines.append("- none")
    lines += [
        "",
        "Acceptance interval per metric is the 5th to 95th percentile of this "
        "reference population. A repetition falling outside the interval on a "
        "metric is flagged, and the flag is passed to the vision language model "
        "as the thing to explain.",
        "",
        "| Metric | Check | n | p5 | Median | p95 | Mean | SD |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for m, b in bands["metrics"].items():
        if b.get("insufficient_data"):
            continue
        lines.append(
            f"| {m} | {b['check']} | {b['n']} | {b['p5']} | {b['median']} | "
            f"{b['p95']} | {b['mean']} | {b['sd']} |"
        )
    lines += [
        "",
        "## How to read this",
        "",
        "`two_sided` means both extremes are faults. `upper_only` means only a "
        "high value is a fault, for example trunk lean. `lower_only` means only "
        "a low value is a fault, for example range of motion.",
        "",
        "## Validation planned for the next phase",
        "",
        "Deliberately incorrect repetitions will be recorded and passed through "
        "the same pipeline. Each fault type should fall outside the band on the "
        "metric that describes it. Any fault the bands fail to catch is a "
        "documented limit of the rule layer and becomes a case for the vision "
        "language model to handle instead.",
    ]
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exercises", nargs="*", default=None)
    ap.add_argument("--min-conf", type=float, default=0.55)
    ap.add_argument("--min-frontality", type=float, default=0.30)
    ap.add_argument("--max-frontality", type=float, default=1.40)
    ap.add_argument("--uniform-view-gate", action="store_true",
                    help="apply one frontality band to every movement instead "
                         "of the per-exercise defaults")
    args = ap.parse_args()

    tc.ensure_dirs()
    all_reps = load_reps(args.exercises)
    if all_reps.empty:
        print("No repetition metrics found. Run stage 2 first.")
        return

    for exercise, grp in all_reps.groupby("exercise"):
        if args.uniform_view_gate:
            min_front, max_front = args.min_frontality, args.max_frontality
        else:
            min_front, max_front = tc.frontality_bounds(
                exercise, (args.min_frontality, args.max_frontality))
        gated = apply_quality_gates(
            grp.copy(), args.min_conf, min_front, max_front
        )
        if len(gated) < 20:
            print(f"[skip] {exercise}: only {len(gated)} usable reps, need at least 20.")
            continue

        bands = build_bands(gated, exercise)
        base = tc.bands_dir() / exercise
        (base.parent).mkdir(parents=True, exist_ok=True)

        Path(f"{base}_bands.json").write_text(json.dumps(bands, indent=2))
        gated.to_csv(f"{base}_reps.csv", index=False)
        plot_histograms(gated, bands, Path(f"{base}_hist.png"))
        write_report(bands, Path(f"{base}_report.md"))

        print(f"\n=== {exercise} ===")
        print(f"  accepted {bands['n_reps_accepted']} reps "
              f"from {bands['n_videos']} videos "
              f"(dropped {bands['n_reps_before_gates'] - bands['n_reps_accepted']})")
        for m, b in bands["metrics"].items():
            if b.get("insufficient_data"):
                continue
            print(f"  {m:<28} band [{b['p5']:>7}, {b['p95']:>7}]  median {b['median']}")
        print(f"  written to {base}_*.json/.csv/.png/.md")


if __name__ == "__main__":
    main()