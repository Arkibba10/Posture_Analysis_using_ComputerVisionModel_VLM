"""
Analyze the returned Google Form expert-review export as binary verdicts.

This is a separate analysis from analyze_ratings.py. The Google Form export
contains 21 ``Correct``/``Incorrect`` verdict columns but no item_id,
fault_present, fault_type, or D1-D4 scores. The 21 verdict columns are mapped
in form order to R01-R21, which is the order in rating_items.csv.

Outputs:
    <out-dir>/binary_verdict_analysis.md
    <out-dir>/binary_verdict_items.csv
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

GROUP_ORDER = ["TP", "FN", "TN", "FP"]
SOURCE_ORDER = ["model", "fallback"]
VERDICT_MAP = {"correct": 1, "incorrect": 0}
ITEM_ORDER = [f"R{i:02d}" for i in range(1, 22)]


def norm_verdict(value: object) -> int | None:
    if pd.isna(value):
        return None
    return VERDICT_MAP.get(str(value).strip().lower())


def f3(value: float) -> str:
    if pd.isna(value) or not np.isfinite(float(value)):
        return "n/a"
    return f"{float(value):.3f}"


def frac(count: int, total: int) -> str:
    if total <= 0:
        return "0/0 (n/a)"
    return f"{count}/{total} ({count / total:.3f})"


def verdict_word(value: int) -> str:
    return "Correct" if int(value) == 1 else "Incorrect"


def agreement_word(a: int, b: int) -> str:
    if a == 1 and b == 1:
        return "Both Correct"
    if a == 0 and b == 0:
        return "Both Incorrect"
    return "Disagreement"


def scope_rows(wide: pd.DataFrame, column: str, names: list[str]) -> list[dict]:
    rows = []
    for name in names:
        sub = wide[wide[column] == name]
        n = len(sub)
        both_correct = int(((sub["A"] == 1) & (sub["B"] == 1)).sum())
        both_incorrect = int(((sub["A"] == 0) & (sub["B"] == 0)).sum())
        disagree = int((sub["A"] != sub["B"]).sum())
        rows.append({
            "name": name,
            "items": n,
            "verdicts": 2 * n,
            "a_correct": int((sub["A"] == 1).sum()),
            "b_correct": int((sub["B"] == 1).sum()),
            "both_correct": both_correct,
            "both_incorrect": both_incorrect,
            "disagree": disagree,
            "agree": both_correct + both_incorrect,
        })
    return rows


def scope_table(lines: list[str], title: str, rows: list[dict]) -> None:
    lines += [
        f"### {title}",
        "",
        "| Scope | Items rated | Verdicts | A: Correct | B: Correct | "
        "Both Correct | Both Incorrect | Disagreement | Exact agreement |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['name']} | {r['items']} | {r['verdicts']} | "
            f"{r['a_correct']} | {r['b_correct']} | {r['both_correct']} | "
            f"{r['both_incorrect']} | {r['disagree']} | "
            f"{frac(r['agree'], r['items'])} |")
    lines.append("")


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--responses", type=Path, required=True)
    ap.add_argument("--items", type=Path, required=True)
    ap.add_argument("--key", type=Path, required=True)
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=Path(r"E:\G12\G12\work\eval_metrics"),
    )
    args = ap.parse_args()

    responses = pd.read_csv(args.responses)
    verdict_cols = [
        c for c in responses.columns
        if c.strip().lower().startswith("verdict")
    ]
    if len(verdict_cols) != 21:
        raise SystemExit(
            f"Expected 21 verdict columns, found {len(verdict_cols)}: {verdict_cols}"
        )
    if len(responses) != 2:
        raise SystemExit(
            f"Expected exactly 2 respondent rows, found {len(responses)}"
        )

    items = pd.read_csv(args.items)
    if items["item_id"].astype(str).tolist() != ITEM_ORDER:
        raise SystemExit(
            "rating_items.csv is not in R01-R21 form order; refusing to guess "
            "the verdict-column mapping."
        )

    key = pd.read_csv(args.key).set_index("item_id")
    missing_key = [item for item in ITEM_ORDER if item not in key.index]
    if missing_key:
        raise SystemExit(f"rating_key.csv is missing items: {missing_key}")

    responses = responses.copy()
    responses["_timestamp"] = pd.to_datetime(
        responses["Timestamp"], errors="coerce"
    )
    if responses["_timestamp"].isna().any():
        raise SystemExit("Could not parse every response Timestamp.")
    responses = responses.sort_values(
        "_timestamp", kind="stable"
    ).reset_index(drop=True)
    rater_names = ["A", "B"]

    records = []
    invalid = []
    for response_index, row in responses.iterrows():
        rater = rater_names[response_index]
        for column, item_id in zip(verdict_cols, ITEM_ORDER):
            value = norm_verdict(row[column])
            if value is None:
                invalid.append(f"{rater}/{item_id}/{column}: {row[column]!r}")
            records.append({
                "item_id": item_id,
                "rater": rater,
                "verdict_binary": value,
                "verdict": verdict_word(value) if value is not None else "Invalid",
            })

    if invalid:
        lines = ["Invalid or missing verdicts:"]
        lines += [f"- {entry}" for entry in invalid]
        raise SystemExit("\n".join(lines))

    long = pd.DataFrame(records)
    long = long.merge(
        key[["group", "source"]],
        left_on="item_id",
        right_index=True,
        how="left",
        validate="many_to_one",
    )
    if long[["group", "source"]].isna().any().any():
        raise SystemExit("Some items are missing group/source values in the key.")

    wide = long.pivot(
        index="item_id", columns="rater", values="verdict_binary"
    ).reindex(ITEM_ORDER)
    wide["A"] = wide["A"].astype(int)
    wide["B"] = wide["B"].astype(int)
    wide["exercise"] = (
        items.set_index("item_id").loc[ITEM_ORDER, "exercise"].to_numpy()
    )
    wide["group"] = key.loc[ITEM_ORDER, "group"].to_numpy()
    wide["source"] = key.loc[ITEM_ORDER, "source"].to_numpy()
    wide["agreement"] = [
        agreement_word(a, b) for a, b in zip(wide["A"], wide["B"])
    ]

    n_items = len(wide)
    both_correct = int(((wide["A"] == 1) & (wide["B"] == 1)).sum())
    both_incorrect = int(((wide["A"] == 0) & (wide["B"] == 0)).sum())
    disagreements = int((wide["A"] != wide["B"]).sum())
    agreements = both_correct + both_incorrect
    if wide["A"].nunique() > 1 and wide["B"].nunique() > 1:
        kappa = cohen_kappa_score(wide["A"], wide["B"])
    else:
        kappa = np.nan

    per_item = wide.reset_index()[[
        "item_id", "exercise", "group", "source", "A", "B", "agreement"
    ]].copy()
    per_item["A"] = per_item["A"].map(verdict_word)
    per_item["B"] = per_item["B"].map(verdict_word)
    per_item = per_item.rename(columns={"A": "rater_A", "B": "rater_B"})

    group_rows = scope_rows(wide, "group", GROUP_ORDER)
    source_rows = scope_rows(wide, "source", SOURCE_ORDER)

    lines = [
        "# Binary verdict analysis of returned expert reviews",
        "",
        "**This is not the D1-D4 Level 3/4 rubric analysis.** The returned Google "
        "Form export contains only `Correct`/`Incorrect` verdicts. It has no "
        "`item_id`, `fault_present`, `fault_type`, or D1-D4 scores, so "
        "`analyze_ratings.py` was not used and `level3_level4.md` was not written.",
        "",
        "The 21 verdict columns are mapped in form order to `R01`-`R21`, matching "
        "`rating_items.csv`. Rater A is the earliest response; Rater B is the "
        "later response. Reviewer names and emails are omitted from this report.",
        "",
        "## Input checks",
        "",
        f"- Respondents: **{len(responses)}**",
        f"- Verdict columns: **{len(verdict_cols)}**",
        f"- Items mapped: **{n_items}/21** (`R01`-`R21`)",
        f"- Missing or invalid verdicts: **{len(invalid)}**",
        f"- Items with a verdict from both raters: **{n_items}/{n_items}**",
        "",
        "## Overall verdict counts",
        "",
        "| Rater | Correct | Incorrect | Total |",
        "|---|---:|---:|---:|",
        f"| A | {int((wide['A'] == 1).sum())} | {int((wide['A'] == 0).sum())} | {n_items} |",
        f"| B | {int((wide['B'] == 1).sum())} | {int((wide['B'] == 0).sum())} | {n_items} |",
        "",
        "## Inter-rater agreement",
        "",
        "| Both Correct | Both Incorrect | Disagreement | Exact agreement | Cohen's kappa |",
        "|---:|---:|---:|---:|---:|",
        f"| {both_correct} | {both_incorrect} | {disagreements} | "
        f"{frac(agreements, n_items)} | {f3(kappa)} |",
        "",
        "## Rated item counts",
        "",
        f"All **{n_items}** items were rated by both raters, giving **{2 * n_items}** "
        "verdicts. The tables below split the same items by detection outcome and "
        "by feedback source.",
        "",
    ]
    scope_table(lines, "By outcome group", group_rows)
    scope_table(lines, "By feedback source", source_rows)

    lines += [
        "## Group-by-source item counts",
        "",
        "| Group | Model | Fallback | Total |",
        "|---|---:|---:|---:|",
    ]
    for group in GROUP_ORDER:
        sub = wide[wide["group"] == group]
        model_n = int((sub["source"] == "model").sum())
        fallback_n = int((sub["source"] == "fallback").sum())
        lines.append(f"| {group} | {model_n} | {fallback_n} | {len(sub)} |")
    lines.append(
        f"| **Total** | **{int((wide['source'] == 'model').sum())}** | "
        f"**{int((wide['source'] == 'fallback').sum())}** | **{n_items}** |"
    )
    lines.append("")

    lines += [
        "## Per-item verdicts",
        "",
        "| Item | Exercise | Group | Source | Rater A | Rater B | Agreement |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in per_item.itertuples(index=False):
        lines.append(
            f"| {row.item_id} | {row.exercise} | {row.group} | {row.source} | "
            f"{row.rater_A} | {row.rater_B} | {row.agreement} |"
        )
    lines.append("")

    disagreement_rows = per_item[per_item["agreement"] == "Disagreement"]
    lines += ["## Disagreements", ""]
    if len(disagreement_rows):
        for row in disagreement_rows.itertuples(index=False):
            lines.append(
                f"- {row.item_id} ({row.group}, {row.source}): "
                f"A={row.rater_A}, B={row.rater_B}"
            )
    else:
        lines.append("None.")
    lines.append("")

    overall_col = "Overall Review for every comment from the model ( if any)"
    if overall_col in responses.columns:
        lines += ["## Overall comments (names and emails omitted)", ""]
        for rater, (_, row) in zip(rater_names, responses.iterrows()):
            comment = "" if pd.isna(row[overall_col]) else str(row[overall_col]).strip()
            lines.append(f"- **Rater {rater}:** {comment if comment else '(blank)'}")
        lines.append("")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    md_path = args.out_dir / "binary_verdict_analysis.md"
    csv_path = args.out_dir / "binary_verdict_items.csv"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    per_item.to_csv(csv_path, index=False)
    print(f"Wrote {md_path} ({n_items} items)")
    print(f"Wrote {csv_path} ({n_items} items)")


if __name__ == "__main__":
    main()
