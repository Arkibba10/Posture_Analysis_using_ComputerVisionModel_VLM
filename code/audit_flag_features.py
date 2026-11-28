"""
audit_flag_features.py
Group-and-count over the Mahalanobis flag explanations.

Compares which features drive flags on labelled faults and on not-measurable
controls. No re-extraction: it reads the `flagged_reps.csv` written by
train_form_oneclass.py.

Usage
-----
python audit_flag_features.py                       # all exercises
python audit_flag_features.py --exercise lat_pulldown
"""

from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

import thesis_common as tc

CONTRIBUTOR = re.compile(r"([^;]+?)\s+(?:high|low)\s+\(([^,]+),\s*([\d.]+)%\)")


def contributions(text: str):
    return [(name.strip(), float(pct))
            for name, _, pct in CONTRIBUTOR.findall(str(text))]


def audit(path: Path) -> None:
    df = pd.read_csv(path)
    if df.empty:
        return
    print(f"\n=== {path.parent.name} ===  flagged reps: {len(df)}")
    print(pd.crosstab(df["top_feature_pretty"], df["fault_group"]).to_string())

    for group in sorted(df["fault_group"].unique()):
        sub = df[df["fault_group"] == group]
        counts: Counter = Counter()
        shares: dict = defaultdict(list)
        for _, row in sub.iterrows():
            for name, pct in contributions(row["top_contributors"]):
                counts[name] += 1
                shares[name].append(pct)
        print(f"-- {group}: n={len(sub)}")
        for name, n in counts.most_common():
            mean_share = sum(shares[name]) / len(shares[name])
            print(f"   {name:<38} {n:2d}/{len(sub)}  mean share {mean_share:4.1f}%")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exercise", default=None)
    args = ap.parse_args()

    base = tc.work() / "form_model"
    paths = ([base / args.exercise / "flagged_reps.csv"] if args.exercise
             else sorted(base.glob("*/flagged_reps.csv")))
    for path in paths:
        if path.exists():
            audit(path)


if __name__ == "__main__":
    main()
