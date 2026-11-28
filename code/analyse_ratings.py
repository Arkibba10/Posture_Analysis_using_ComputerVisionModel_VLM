"""
analyse_ratings.py
Analyse the two completed blind rating sheets for work/rating_round_wide.

The sheets are produced by make_rating_items.py. This script checks that both
raters finished every item, then reports inter-rater agreement, agreement with
the expert key, detector-vs-human confusion, and D1-D4 scores by outcome group.

Usage
-----
python analyse_ratings.py \
    --rating-a work/rating_round_wide/rating_sheet_rater_A.xlsx \
    --rating-b work/rating_round_wide/rating_sheet_rater_B.xlsx \
    --key work/rating_round_wide/rating_key.csv \
    --out work/rating_round_wide/analysis
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix

DIMS = ["D1", "D2", "D3", "D4"]
DIM_NAMES = {
    "D1": "Relevance",
    "D2": "Correctness",
    "D3": "Consequences",
    "D4": "Grounding",
}
RATING_COLS = ["fault_present", "fault_type"] + DIMS


def load_sheet(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name="Ratings")
    needed = ["item_id"] + RATING_COLS
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise SystemExit(f"{path}: missing columns {missing}")
    return df.set_index("item_id")


def fault_number(value: object) -> float:
    s = str(value).strip().lower()
    if s.startswith("yes"):
        return 1.0
    if s.startswith("no"):
        return 0.0
    return np.nan  # "Not sure" and blanks are excluded pairwise


def fmt(value: float) -> str:
    return "n/a" if pd.isna(value) else f"{value:.3f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rating-a", type=Path, required=True)
    ap.add_argument("--rating-b", type=Path, required=True)
    ap.add_argument("--key", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    a = load_sheet(args.rating_a)
    b = load_sheet(args.rating_b)
    key = pd.read_csv(args.key).set_index("item_id")
    common = sorted(set(a.index) & set(b.index) & set(key.index))
    if not common:
        raise SystemExit("No common item_id values between sheets and key.")

    incomplete = []
    for i in common:
        for label, df in (("A", a), ("B", b)):
            for c in RATING_COLS:
                v = df.loc[i, c]
                if pd.isna(v) or (isinstance(v, str) and not v.strip()):
                    incomplete.append(f"{i}/{label}/{c}")
    if incomplete:
        raise SystemExit(
            f"{len(incomplete)} empty rating cell(s); analysis stopped. "
            f"First few: {', '.join(incomplete[:10])}")

    fa = a.loc[common, "fault_present"].map(fault_number)
    fb = b.loc[common, "fault_present"].map(fault_number)
    pair = fa.notna() & fb.notna()
    kappa = cohen_kappa_score(fa[pair], fb[pair]) if pair.sum() > 1 else np.nan
    exact = float((fa[pair] == fb[pair]).mean()) if pair.sum() else np.nan

    expert = key.loc[common, "expert_label"].map({"fault": 1.0, "good": 0.0})
    detector = key.loc[common, "flagged"].astype(bool).astype(float)

    da = a.loc[common, DIMS].apply(pd.to_numeric, errors="coerce")
    db = b.loc[common, DIMS].apply(pd.to_numeric, errors="coerce")
    da.columns = DIMS
    db.columns = DIMS

    lines = [
        "# Blind rating analysis",
        "",
        f"Completed items: **{len(common)}**. "
        f"Fault judgements with 'Not sure' were excluded pairwise "
        f"({int(pair.sum())} usable for agreement).",
        "",
        "## Inter-rater agreement: fault presence",
        "",
        f"- Exact agreement: {fmt(exact)}",
        f"- Cohen's kappa: {fmt(kappa)}",
        "",
        "## Agreement with expert label",
        "",
        "| Rater | Accuracy | Confusion (rows expert fault/good, cols rated fault/good) |",
        "|---|---:|---|",
    ]
    for label, f in (("A", fa), ("B", fb)):
        m = f.notna() & expert.notna()
        acc = float((f[m] == expert[m]).mean()) if m.sum() else np.nan
        cm = confusion_matrix(expert[m], f[m], labels=[1.0, 0.0]) if m.sum() else None
        cm_text = "n/a" if cm is None else (
            f"[{int(cm[0, 0])}, {int(cm[0, 1])}; "
            f"{int(cm[1, 0])}, {int(cm[1, 1])}]")
        lines.append(f"| {label} | {fmt(acc)} | {cm_text} |")

    lines += [
        "",
        "## Detector vs human fault judgement",
        "",
        "| Rater | Human calls fault on detector-flagged | Human calls fault on detector-passed |",
        "|---|---:|---:|",
    ]
    for label, f in (("A", fa), ("B", fb)):
        m = f.notna()
        flagged = detector[m] == 1
        passed = detector[m] == 0
        on_flag = float((f[m][flagged] == 1).mean()) if flagged.any() else np.nan
        on_pass = float((f[m][passed] == 1).mean()) if passed.any() else np.nan
        lines.append(f"| {label} | {fmt(on_flag)} | {fmt(on_pass)} |")

    lines += [
        "",
        "## Feedback quality: D1-D4",
        "",
        "| Dimension | Exact A/B | Within 1 point | Mean abs diff | Spearman | Mean A | Mean B |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for d in DIMS:
        m = da[d].notna() & db[d].notna()
        x, y = da[d][m], db[d][m]
        exact_d = float((x == y).mean()) if m.sum() else np.nan
        within1 = float((x - y).abs() <= 1).mean() if m.sum() else np.nan
        mad = float((x - y).abs().mean()) if m.sum() else np.nan
        rho = float(x.corr(y, method="spearman")) if m.sum() > 2 else np.nan
        lines.append(
            f"| {d} {DIM_NAMES[d]} | {fmt(exact_d)} | {fmt(within1)} | "
            f"{fmt(mad)} | {fmt(rho)} | {fmt(x.mean()) if m.sum() else 'n/a'} | "
            f"{fmt(y.mean()) if m.sum() else 'n/a'} |")

    combined = pd.DataFrame({
        **{f"{d}_A": da[d] for d in DIMS},
        **{f"{d}_B": db[d] for d in DIMS},
    })
    combined["group"] = key.loc[common, "group"].to_numpy()
    combined["source"] = key.loc[common, "source"].to_numpy()
    dim_cols = [f"{d}_{r}" for d in DIMS for r in ("A", "B")]

    lines += ["", "### Mean scores by outcome group", "",
              "| Group | n | " + " | ".join(dim_cols) + " |",
              "|---|---:|" + "---:|" * len(dim_cols)]
    for group, rows in combined.groupby("group"):
        vals = " | ".join(fmt(rows[c].mean()) for c in dim_cols)
        lines.append(f"| {group} | {len(rows)} | {vals} |")

    lines += ["", "### Mean scores by feedback source", "",
              "| Source | n | " + " | ".join(dim_cols) + " |",
              "|---|---:|" + "---:|" * len(dim_cols)]
    for source, rows in combined.groupby("source"):
        vals = " | ".join(fmt(rows[c].mean()) for c in dim_cols)
        lines.append(f"| {source} | {len(rows)} | {vals} |")

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "FINDINGS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    combined.round(3).to_csv(args.out / "dimensions_by_item.csv")
    summary = {
        "n_items": len(common),
        "fault_exact_agreement": exact,
        "fault_cohen_kappa": kappa,
        "dimension_spearman": {
            d: float(da[d].corr(db[d], method="spearman")) for d in DIMS},
    }
    (args.out / "summary.json").write_text(
        json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(f"Wrote {args.out / 'FINDINGS.md'} ({len(common)} items).")


if __name__ == "__main__":
    main()
