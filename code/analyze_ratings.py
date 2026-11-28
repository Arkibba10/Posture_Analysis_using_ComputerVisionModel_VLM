"""
analyze_ratings.py
Analyse the two completed blind-rating sheets for the validated rating package.

Outputs
-------
    <out-dir>/level3_level4.md
    <out-dir>/level3_level4.csv

Usage
-----
python analyze_ratings.py \
    --rating-a work/rating_round_validated/rating_sheet_rater_A.xlsx \
    --rating-b work/rating_round_validated/rating_sheet_rater_B.xlsx \
    --key work/rating_round_validated/rating_key.csv \
    --out-dir work/eval_metrics

Missing ratings are listed explicitly, never silently dropped. Dimension
summaries use the final score, which is the mean of the two raters' scores.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

DIMS = ["D1", "D2", "D3", "D4"]
DIM_NAMES = {
    "D1": "Relevance",
    "D2": "Correctness",
    "D3": "Consequences",
    "D4": "Grounding",
}
REQUIRED_ACCEPT = ["D1", "D2", "D4"]  # D3 is deliberately not required
RATING_FIELDS = ["fault_present", "fault_type", *DIMS]


def fmt(value: float) -> str:
    if pd.isna(value) or not np.isfinite(float(value)):
        return "n/a"
    return f"{float(value):.3f}"


def frac(count: int, total: int) -> str:
    if total <= 0:
        return f"{count}/{total} (n/a)"
    return f"{count}/{total} = {count / total:.3f}"


def parse_yes_no(value: object) -> float:
    s = str(value).strip().lower()
    if s.startswith("yes"):
        return 1.0
    if s.startswith("no"):
        return 0.0
    return np.nan


def load_sheet(path: Path, label: str) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name="Ratings")
    needed = ["item_id", *RATING_FIELDS]
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise SystemExit(f"{label}: {path} is missing columns {missing}")
    df = df.set_index("item_id")
    if df.index.has_duplicates:
        dupes = sorted(df.index[df.index.duplicated()].astype(str).unique())
        raise SystemExit(f"{label}: duplicate item_id values: {dupes}")
    return df


def numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").astype(float)


def stat_row(df: pd.DataFrame, dimension: str, scope: str, name: str) -> dict:
    x = df[f"{dimension}_final"].dropna()
    n = len(x)
    ge4 = int((x >= 4).sum())
    return {
        "scope": scope,
        "group": name,
        "dimension": dimension,
        "n": n,
        "mean": float(x.mean()) if n else np.nan,
        "sd": float(x.std(ddof=1)) if n > 1 else np.nan,
        "median": float(x.median()) if n else np.nan,
        "ge4_count": ge4,
        "ge4_share": ge4 / n if n else np.nan,
    }


def stats_table(lines: list[str], rows: list[dict], title: str) -> None:
    lines += [f"### {title}", "",
              "| Dimension | Group | n | Mean | SD | Median | Scored 4 or more |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(
            f"| {r['dimension']} {DIM_NAMES[r['dimension']]} | {r['group']} | "
            f"{r['n']} | {fmt(r['mean'])} | {fmt(r['sd'])} | {fmt(r['median'])} | "
            f"{frac(r['ge4_count'], r['n'])} |")
    lines.append("")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rating-a", type=Path, required=True)
    ap.add_argument("--rating-b", type=Path, required=True)
    ap.add_argument("--key", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, default=Path(r"E:\G12\G12\work\eval_metrics"))
    args = ap.parse_args()

    a = load_sheet(args.rating_a, "Rater A")
    b = load_sheet(args.rating_b, "Rater B")
    key = pd.read_csv(args.key).set_index("item_id")

    common = sorted(set(a.index) & set(b.index) & set(key.index))
    if not common:
        raise SystemExit("No common item_id values between the two sheets and the key.")

    only_a = sorted(set(a.index) - set(b.index) - set(common))
    only_b = sorted(set(b.index) - set(a.index) - set(common))
    only_key = sorted(set(key.index) - set(a.index) - set(b.index))
    missing_cells = []
    for item in common:
        for label, df in (("A", a), ("B", b)):
            for field in RATING_FIELDS:
                value = df.loc[item, field]
                if pd.isna(value) or (isinstance(value, str) and not value.strip()):
                    missing_cells.append(f"{item}/{label}/{field}")

    out = pd.DataFrame(index=pd.Index(common, name="item_id"))
    out["exercise"] = key.loc[common, "exercise"].to_numpy()
    out["group"] = key.loc[common, "group"].to_numpy()
    out["source"] = key.loc[common, "source"].to_numpy()
    out["expert_label"] = key.loc[common, "expert_label"].to_numpy()
    out["flagged"] = key.loc[common, "flagged"].astype(bool).to_numpy()

    fa = a.loc[common, "fault_present"].map(parse_yes_no)
    fb = b.loc[common, "fault_present"].map(parse_yes_no)
    out["fault_A_raw"] = a.loc[common, "fault_present"].to_numpy()
    out["fault_B_raw"] = b.loc[common, "fault_present"].to_numpy()

    expert = out["expert_label"].map({"fault": "fault", "good": "good"})
    consensus = []
    label_sources = []
    for item in common:
        x, y = fa.loc[item], fb.loc[item]
        if x == 1 and y == 1:
            consensus.append("fault")
            label_sources.append("both raters")
        elif x == 0 and y == 0:
            consensus.append("good")
            label_sources.append("both raters")
        else:
            consensus.append(expert.loc[item])
            label_sources.append("expert video label")
    out["consensus_label"] = consensus
    out["label_source"] = label_sources
    out["label_fallback"] = (out["label_source"] == "expert video label")

    dim_missing = []
    for d in DIMS:
        da = numeric(a.loc[common, d])
        db = numeric(b.loc[common, d])
        out[f"{d}_A"] = da.to_numpy()
        out[f"{d}_B"] = db.to_numpy()
        final = []
        n_raters = []
        for item in common:
            vals = [da.loc[item], db.loc[item]]
            usable = [v for v in vals if pd.notna(v)]
            final.append(float(np.mean(usable)) if usable else np.nan)
            n_raters.append(len(usable))
        out[f"{d}_final"] = final
        out[f"{d}_raters_used"] = n_raters
        dim_missing += [f"{item}/{label}/{d}" for item in common
                        for label, series in (("A", da), ("B", db))
                        if pd.isna(series.loc[item])]

    missing_fields = {item: [] for item in common}
    for cell in missing_cells + dim_missing:
        item, label, field = cell.split("/", 2)
        missing_fields.setdefault(item, []).append(f"{label}:{field}")
    out["missing_fields"] = ["; ".join(missing_fields[i]) for i in common]

    acceptable = []
    for item in common:
        vals = [out.loc[item, f"{d}_final"] for d in REQUIRED_ACCEPT]
        usable = [v for v in vals if pd.notna(v)]
        acceptable.append(bool(len(usable) == len(REQUIRED_ACCEPT)
                               and all(v >= 4 for v in usable)))
    out["response_acceptable"] = acceptable
    out["detection_correct"] = [
        bool(out.loc[i, "flagged"]) == (out.loc[i, "consensus_label"] == "fault")
        for i in common
    ]
    out["success_category"] = [
        "correct+acceptable" if r.detection_correct and r.response_acceptable
        else "correct+not_acceptable" if r.detection_correct
        else "wrong+acceptable" if r.response_acceptable
        else "wrong+not_acceptable"
        for r in out.itertuples()
    ]

    lines = [
        "# Level 3 and Level 4 rating analysis",
        "",
        f"Joined items: **{len(common)}**. "
        f"Fault-judgement fallbacks to the expert video label: "
        f"**{int(out['label_fallback'].sum())}/{len(common)}**.",
        "",
        "Final scores are the mean of the two raters. Dimension summaries use ",
        "those final scores. Missing ratings are listed below; they are not ",
        "silently dropped.",
        "",
        "## Missing ratings and join problems",
        "",
    ]
    if missing_cells or only_a or only_b or only_key:
        lines += [
            f"- Missing rating cells: **{len(set(missing_cells + dim_missing))}**.",
        ]
        for cell in sorted(set(missing_cells + dim_missing)):
            lines.append(f"  - {cell}")
        if only_a:
            lines.append(f"- Only in rater A: {', '.join(map(str, only_a))}")
        if only_b:
            lines.append(f"- Only in rater B: {', '.join(map(str, only_b))}")
        if only_key:
            lines.append(f"- Only in the key: {', '.join(map(str, only_key))}")
    else:
        lines.append("None. Every joined item has a value in every rating field.")
    lines.append("")

    overall_rows = [stat_row(out, d, "overall", "all items") for d in DIMS]
    stats_table(lines, overall_rows, "Overall D1-D4 final scores")
    stats_table(lines, [stat_row(out, d, "group", str(g)) for d in DIMS
                        for g in sorted(out["group"].unique())],
                "Final scores by outcome group")
    stats_table(lines, [stat_row(out, d, "source", str(s)) for d in DIMS
                        for s in sorted(out["source"].unique())],
                "Final scores by feedback source")

    lines += [
        "## Inter-rater agreement",
        "",
        "| Dimension | n | Quadratic weighted kappa | Exact agreement | Within 1 point | Items differing by 2 or more |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    large_diffs = []
    for d in DIMS:
        x = numeric(a.loc[common, d])
        y = numeric(b.loc[common, d])
        pair = x.notna() & y.notna()
        xv, yv = x[pair], y[pair]
        n = int(pair.sum())
        if n >= 2 and xv.nunique() > 1 and yv.nunique() > 1:
            kappa = cohen_kappa_score(xv, yv, weights="quadratic")
        else:
            kappa = np.nan
        exact = int((xv == yv).sum())
        within1 = int(((xv - yv).abs() <= 1).sum())
        diff2 = (xv - yv).abs() >= 2
        lines.append(
            f"| {d} {DIM_NAMES[d]} | {n} | {fmt(kappa)} | "
            f"{frac(exact, n)} | {frac(int(within1), n)} | {frac(int(diff2.sum()), n)} |")
        for item in xv[diff2].index:
            large_diffs.append(f"{item}/{d}: A={int(xv.loc[item])}, B={int(yv.loc[item])}")
    lines.append("")
    if large_diffs:
        lines += ["### Items where raters differ by 2 or more", ""]
        lines += [f"- {entry}" for entry in large_diffs]
    else:
        lines.append("No items differ by 2 or more on any dimension.")
    lines.append("")

    table = pd.DataFrame(0, index=[False, True], columns=[False, True])
    for (correct, acceptable), n in out.groupby(
            ["detection_correct", "response_acceptable"], observed=True).size().items():
        table.loc[bool(correct), bool(acceptable)] = int(n)
    correct_n = int(table.loc[True].sum())
    acceptable_and_correct = int(table.loc[True, True])
    lines += [
        "## Detection and response",
        "",
        "Final item label: both raters agreeing Yes or No is used directly; "
        "otherwise the expert video label is used and counted as a fallback. "
        "Detection correct means the detector flag matches that final label. "
        "Response acceptable means D1, D2 and D4 final scores are each 4 or more. "
        "D3 is not required.",
        "",
        "| Detection | Response not acceptable | Response acceptable | Total |",
        "|---|---:|---:|---:|",
        f"| Wrong | {int(table.loc[False, False])} | {int(table.loc[False, True])} | "
        f"{int(table.loc[False].sum())} |",
        f"| Correct | {int(table.loc[True, False])} | {acceptable_and_correct} | "
        f"{correct_n} |",
        f"| Total | {int(table[False].sum())} | {int(table[True].sum())} | {len(out)} |",
        "",
        f"- Conditional success (correct and acceptable / correct): "
        f"{frac(acceptable_and_correct, correct_n)}.",
        f"- Pipeline success (correct and acceptable / all rated items): "
        f"{frac(acceptable_and_correct, len(out))}.",
        "",
        "Pipeline success is a sample figure because the rating sample "
        "over-represents detection errors. It is not an estimate for the full "
        "video pool.",
        "",
    ]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    md_path = args.out_dir / "level3_level4.md"
    csv_path = args.out_dir / "level3_level4.csv"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out.round(6).to_csv(csv_path)
    print(f"Wrote {md_path} ({len(out)} items)")
    print(f"Wrote {csv_path} ({len(out)} items)")


if __name__ == "__main__":
    main()
