"""
compare_baselines.py
Compare the fitted one-class detector with non-expert baselines on the saved
test repetitions. No expert ratings are used here.

Baselines
---------
1. all_pass / all_flag: trivial no-skill bounds.
2. Any-2SD: flag if any single feature is more than 2 SD from the good-training
   mean. Fitted on good training reps only, so it uses no fault labels.
3. one_class_svm and isolation_forest: the other fitted detectors already
   reported in results.json.

Usage
-----
python compare_baselines.py \
    --form-model-dir work/form_model_9 \
    --exercises lat_pulldown barbell_biceps_curl \
    --out work/baseline_comparison/validated.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from train_form_oneclass import FEATURES


def counts(df: pd.DataFrame, column: str = "flagged") -> tuple[int, int, int, int, int, int]:
    fault = df[df["set"] == "bad_fault"]
    control = df[df["set"] == "bad_control"]
    held = df[df["set"] == "good_heldout"]
    tp = int(fault[column].sum())
    cf = int(control[column].sum())
    gf = int(held[column].sum())
    return tp, len(fault), cf, len(control), gf, len(held)


def frac(a: int, b: int) -> str:
    return f"{a}/{b}" if b else "n/a"


def any_2sd(df: pd.DataFrame, features: list[str]) -> pd.Series:
    train = df[df["set"] == "good_train"]
    mu = train[features].mean()
    sd = train[features].std(ddof=0).replace(0, np.nan)
    z = (df[features] - mu) / sd
    return (z.abs() > 2).any(axis=1)


def model_rows(results_path: Path) -> list[dict]:
    if not results_path.exists():
        return []
    return json.loads(results_path.read_text(encoding="utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--form-model-dir", type=Path, required=True)
    ap.add_argument("--exercises", nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    lines = [
        "# Non-expert baseline comparison",
        "",
        "No expert ratings are used. All baselines are evaluated on the same "
        "saved test repetitions. `Any-2SD` is fitted on good training reps only.",
        "",
        "| Exercise | Method | Fault detection | Control flags | Held-good flags |",
        "|---|---|---:|---:|---:|",
    ]

    for ex in args.exercises:
        base = args.form_model_dir / ex / ex
        scores_p = base / "rep_scores.csv"
        if not scores_p.exists():
            print(f"[skip] {ex}: no {scores_p}")
            continue
        df = pd.read_csv(scores_p)
        features = [f for f in FEATURES if f in df.columns]

        variants = {
            "Mahalanobis (our detector)": df["flagged"].astype(bool),
            "Any-2SD rule": any_2sd(df, features),
            "all_pass": pd.Series(False, index=df.index),
            "all_flag": pd.Series(True, index=df.index),
        }
        for name, flags in variants.items():
            work = df.copy()
            work["flagged"] = flags.to_numpy()
            tp, nf, cf, nc, gf, ng = counts(work)
            lines.append(
                f"| {ex} | {name} | {frac(tp, nf)} | {frac(cf, nc)} | {frac(gf, ng)} |")

        for row in model_rows(base / "results.json"):
            name = row["model"]
            if name == "mahalanobis":
                continue
            if any(row.get(k) is None for k in
                   ("bad_detection", "heldout_good_fpr")):
                continue
            tp = int(round(row["bad_detection"] * row["n_bad"]))
            cf = 0 if row["n_control"] == 0 else \
                int(round((row["control_flag_rate"] or 0) * row["n_control"]))
            gf = int(round(row["heldout_good_fpr"] * row["n_heldout_good"]))
            lines.append(
                f"| {ex} | {name} (saved) | {frac(tp, row['n_bad'])} | "
                f"{frac(cf, row['n_control'])} | {frac(gf, row['n_heldout_good'])} |")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
