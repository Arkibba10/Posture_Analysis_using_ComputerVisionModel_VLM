"""
level2_metrics.py
Compute Level 2 metrics from the saved validated form-model scores.

The script is read-only with respect to work/form_model. It writes only:
    work/eval_metrics/level2.csv
    work/eval_metrics/level2.md

Definitions
-----------
TP/FN come from set == "bad_fault" (flagged or not).
FP/TN come from set == "good_heldout" (flagged or not).

Counts are reported next to every rate. Wilson intervals are given for
proportions. For F1, the Wilson interval is a Wilson-style interval on the
ratio 2TP/(2TP+FP+FN), using effective successes 2TP and effective trials
2TP+FP+FN; macro F1 has no single binomial denominator, so it is point-only.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import pandas as pd

Z95 = 1.959963984540054  # two-sided normal quantile for 95% coverage
# Canonical run: work/form_model, expanded stage-2 coverage, side views accepted
# for push-up only. These counts are asserted so a silent model drift fails.
EXPECTED = {
    "lat_pulldown": {"tp": 10, "fn": 1, "fp": 1, "tn": 5},
    "barbell_biceps_curl": {"tp": 8, "fn": 3, "fp": 3, "tn": 23},
    "deadlift": {"tp": 0, "fn": 1, "fp": 1, "tn": 10},
    "pull_up": {"tp": 1, "fn": 0, "fp": 9, "tn": 37},
    "push_up": {"tp": 4, "fn": 0, "fp": 2, "tn": 26},
    "squat": {"tp": 2, "fn": 6, "fp": 2, "tn": 21},
    "bench_press": {"tp": 0, "fn": 0, "fp": 1, "tn": 15},
    "hammer_curl": {"tp": 0, "fn": 1, "fp": 12, "tn": 24},
    "shoulder_press": {"tp": 10, "fn": 5, "fp": 9, "tn": 7},
}
HEADLINE = ["lat_pulldown", "barbell_biceps_curl"]
COUNT_ONLY = ["deadlift", "pull_up", "push_up", "squat",
              "bench_press", "hammer_curl", "shoulder_press"]
ALL = HEADLINE + COUNT_ONLY


def wilson(x: int, n: int, z: float = Z95) -> tuple[float, float]:
    """95% Wilson score interval for a binomial proportion x/n."""
    if n <= 0:
        return float("nan"), float("nan")
    p = x / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, centre - half), min(1.0, centre + half)


def rate_text(x: int, n: int) -> str:
    lo, hi = wilson(x, n)
    if n <= 0:
        return f"{x}/{n} (n/a)"
    return f"{x}/{n} = {x / n:.3f} [95% Wilson {lo:.3f}, {hi:.3f}]"


def f1_text(tp: int, fp: int, fn: int) -> str:
    n = 2 * tp + fp + fn
    if n <= 0:
        return f"{2 * tp}/{n} (n/a; n/a)"
    value = 2 * tp / n
    lo, hi = wilson(2 * tp, n)
    return f"{2 * tp}/{n} = {value:.3f} [95% Wilson-style {lo:.3f}, {hi:.3f}]"


def fmt(value: float) -> str:
    return "n/a" if not math.isfinite(value) else f"{value:.3f}"


def metrics(path: Path) -> dict:
    df = pd.read_csv(path)
    if "set" not in df.columns or "flagged" not in df.columns:
        raise SystemExit(f"{path}: missing 'set' or 'flagged' column")
    flagged = df["flagged"].astype(bool)
    fault = df["set"].eq("bad_fault")
    held = df["set"].eq("good_heldout")
    tp = int((fault & flagged).sum())
    fn = int((fault & ~flagged).sum())
    fp = int((held & flagged).sum())
    tn = int((held & ~flagged).sum())
    ctrl = df["set"].eq("bad_control")
    control_flagged = int((ctrl & flagged).sum())
    control_total = int(ctrl.sum())

    precision = tp / (tp + fp) if (tp + fp) else float("nan")
    recall = tp / (tp + fn) if (tp + fn) else float("nan")
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else float("nan")
    return {
        "path": path,
        "tp": tp, "fn": fn, "fp": fp, "tn": tn,
        "control_flagged": control_flagged, "control_total": control_total,
        "precision": precision, "recall": recall, "f1": f1,
    }


def score_path(form_model_dir: Path, exercise: str) -> Path:
    direct = form_model_dir / exercise / "rep_scores.csv"
    nested = form_model_dir / exercise / exercise / "rep_scores.csv"
    return direct if direct.exists() else nested


def coverage(path: Path) -> dict:
    """How many videos and repetitions each set contributed to this exercise."""
    df = pd.read_csv(path)
    s = df["set"]
    good = s.isin(["good_train", "good_heldout"])
    return {
        "good_videos": int(df.loc[good, "video_id"].nunique()),
        "good_reps": int(good.sum()),
        "train_reps": int(s.eq("good_train").sum()),
        "held_reps": int(s.eq("good_heldout").sum()),
        "fault_reps": int(s.eq("bad_fault").sum()),
        "control_reps": int(s.eq("bad_control").sum()),
        "unlab_reps": int(s.eq("bad_unlabeled").sum()),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--form-model-dir", type=Path,
                    default=Path(r"E:\G12\G12\work\form_model"))
    ap.add_argument("--out-dir", type=Path,
                    default=Path(r"E:\G12\G12\work\eval_metrics"))
    args = ap.parse_args()

    loaded = {}
    cover = {}
    for ex in ALL:
        p = score_path(args.form_model_dir, ex)
        if not p.exists():
            raise SystemExit(f"STOP: missing validated score file for {ex}: {p}")
        loaded[ex] = metrics(p)
        cover[ex] = coverage(p)

    for ex, want in EXPECTED.items():
        got = {k: loaded[ex][k] for k in ("tp", "fn", "fp", "tn")}
        if got != want:
            print(f"STOP: {ex} counts do not match the validated headline model")
            print(f"  expected: TP {want['tp']}, FN {want['fn']}, "
                  f"FP {want['fp']}, TN {want['tn']}")
            print(f"  found:    TP {got['tp']}, FN {got['fn']}, "
                  f"FP {got['fp']}, TN {got['tn']}")
            raise SystemExit(2)

    rows = []
    lines = [
        "# Level 2 metrics",
        "",
        "Read from the saved validated `work/form_model/<exercise>/rep_scores.csv` ",
        "files. Nothing under `work/form_model` was written to.",
        "",
        "TP/FN are from faulty test repetitions (`set == bad_fault`); ",
        "FP/TN are from held-out good repetitions (`set == good_heldout`). ",
        "Counts are shown next to every rate. Precision and recall have 95% ",
        "Wilson intervals. F1 intervals are Wilson-style intervals on ",
        "`2TP/(2TP+FP+FN)`; macro F1 has no single binomial denominator.",
        "",
        "This is the canonical expanded run. Every scored stage-2 clip is used,",
        "and the viewpoint gate accepts side views for push-up only. Bench",
        "press, hammer curl and shoulder press became measurable for the first",
        "time when their missing clips were scored.",
        "",
        "## Coverage",
        "",
        "| Exercise | Good videos | Good reps (train / held) | Fault reps | Control reps | Unlabelled |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    for ex in ALL:
        c = cover[ex]
        lines.append(
            f"| {ex} | {c['good_videos']} | {c['good_reps']} "
            f"({c['train_reps']} / {c['held_reps']}) | {c['fault_reps']} | "
            f"{c['control_reps']} | {c['unlab_reps']} |")

    lines += [
        "",
        "## Headline exercises",
        "",
        "| Exercise | TP | FN | FP | TN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---|---|---|",
    ]

    for ex in HEADLINE:
        m = loaded[ex]
        lines.append(
            f"| {ex} | {m['tp']} | {m['fn']} | {m['fp']} | {m['tn']} | "
            f"{rate_text(m['tp'], m['tp'] + m['fp'])} | "
            f"{rate_text(m['tp'], m['tp'] + m['fn'])} | "
            f"{f1_text(m['tp'], m['fp'], m['fn'])} |"
        )
        for metric, value, x, n, kind in (
            ("TP_rate_of_faults", m["tp"] / (m["tp"] + m["fn"]),
             m["tp"], m["tp"] + m["fn"], "Wilson"),
            ("FN_rate_of_faults", m["fn"] / (m["tp"] + m["fn"]),
             m["fn"], m["tp"] + m["fn"], "Wilson"),
            ("FP_rate_of_heldout_good", m["fp"] / (m["fp"] + m["tn"]),
             m["fp"], m["fp"] + m["tn"], "Wilson"),
            ("TN_rate_of_heldout_good", m["tn"] / (m["fp"] + m["tn"]),
             m["tn"], m["fp"] + m["tn"], "Wilson"),
            ("precision", m["precision"], m["tp"], m["tp"] + m["fp"], "Wilson"),
            ("recall", m["recall"], m["tp"], m["tp"] + m["fn"], "Wilson"),
            ("f1", m["f1"], 2 * m["tp"], 2 * m["tp"] + m["fp"] + m["fn"],
             "Wilson-style"),
        ):
            lo, hi = wilson(x, n)
            rows.append({
                "exercise": ex, "metric": metric, "count": x,
                "trials": n, "value": value, "ci_low": lo, "ci_high": hi,
                "interval": kind,
            })

    pooled = {k: sum(loaded[ex][k] for ex in HEADLINE)
              for k in ("tp", "fn", "fp", "tn")}
    micro_precision = pooled["tp"] / (pooled["tp"] + pooled["fp"])
    micro_recall = pooled["tp"] / (pooled["tp"] + pooled["fn"])
    micro_f1 = 2 * pooled["tp"] / (
        2 * pooled["tp"] + pooled["fp"] + pooled["fn"])
    macro_f1 = sum(loaded[ex]["f1"] for ex in HEADLINE) / len(HEADLINE)

    lines += [
        "",
        "## Pooled and macro summaries",
        "",
        f"- Pooled counts: TP {pooled['tp']}, FN {pooled['fn']}, "
        f"FP {pooled['fp']}, TN {pooled['tn']}.",
        f"- Micro precision: {rate_text(pooled['tp'], pooled['tp'] + pooled['fp'])}.",
        f"- Micro recall: {rate_text(pooled['tp'], pooled['tp'] + pooled['fn'])}.",
        f"- Micro F1: {f1_text(pooled['tp'], pooled['fp'], pooled['fn'])}.",
        f"- Macro F1: mean of {fmt(loaded['lat_pulldown']['f1'])} (lat) and "
        f"{fmt(loaded['barbell_biceps_curl']['f1'])} (curl) = **{macro_f1:.3f}** "
        "(point only; no Wilson interval).",
        "",
        "## Counts only: exercises not used for the headline rates",
        "",
        "No rate or percentage is reported for these exercises. Bench press has",
        "no labelled fault repetitions, so detection is undefined; its control",
        "flags are the only evidence. Hammer curl and shoulder press are now",
        "measured on enough held-out good repetitions to show they fail as",
        "general-purpose detectors, and the app marks them experimental.",
        "",
        "| Exercise | TP | FN | FP | TN | Control flagged |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    for ex in COUNT_ONLY:
        m = loaded[ex]
        lines.append(
            f"| {ex} | {m['tp']} | {m['fn']} | {m['fp']} | {m['tn']} | "
            f"{m['control_flagged']}/{m['control_total']} |")
        for metric, x, n in (
            ("TP_count", m["tp"], m["tp"] + m["fn"]),
            ("FN_count", m["fn"], m["tp"] + m["fn"]),
            ("FP_count", m["fp"], m["fp"] + m["tn"]),
            ("TN_count", m["tn"], m["fp"] + m["tn"]),
        ):
            rows.append({
                "exercise": ex, "metric": metric, "count": x, "trials": n,
                "value": "", "ci_low": "", "ci_high": "", "interval": "count only",
            })
        rows.append({
            "exercise": ex, "metric": "control_flagged", "count": m["control_flagged"],
            "trials": m["control_total"], "value": "", "ci_low": "", "ci_high": "",
            "interval": "count only",
        })

    for metric, value, x, n, kind in (
        ("micro_precision", micro_precision, pooled["tp"],
         pooled["tp"] + pooled["fp"], "Wilson"),
        ("micro_recall", micro_recall, pooled["tp"],
         pooled["tp"] + pooled["fn"], "Wilson"),
        ("micro_f1", micro_f1, 2 * pooled["tp"],
         2 * pooled["tp"] + pooled["fp"] + pooled["fn"], "Wilson-style"),
        ("macro_f1", macro_f1, "", "", "point only"),
    ):
        lo, hi = (wilson(x, n) if n != "" else (float("nan"), float("nan")))
        rows.append({
            "exercise": "pooled", "metric": metric, "count": x, "trials": n,
            "value": value, "ci_low": lo, "ci_high": hi, "interval": kind,
        })

    args.out_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).round(6).to_csv(args.out_dir / "level2.csv", index=False)
    (args.out_dir / "level2.md").write_text("\n".join(lines) + "\n",
                                            encoding="utf-8")
    print(f"Wrote {args.out_dir / 'level2.csv'}")
    print(f"Wrote {args.out_dir / 'level2.md'}")


if __name__ == "__main__":
    main()
