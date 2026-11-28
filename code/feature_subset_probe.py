"""Probe whether feature choice changes detection and trunk-lean attribution.

This is an additive experiment. It never overwrites the validated artifacts in
work/form_model; it writes a small comparison table and prints it.

The question is narrow: the full 10-feature model detects lat-pulldown faults
but attributes none of the insufficient-lean reps to a low-direction trunk
feature. Timing/velocity features dominate the explanation. Does removing them
recover attribution, and what does it cost in detection and the camera floor?
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from train_form_oneclass import (
    FEATURES,
    PRETTY,
    MahalanobisModel,
    apply_gates,
    attach_manifest,
    build_source_index,
    load_reps,
    split_by_video,
)

TRUNK_PRETTY = ("average trunk lean", "peak trunk lean",
                "trunk movement during the rep")

SUBSETS: Dict[str, List[str]] = {
    "full": list(FEATURES),
    "no_timing": [f for f in FEATURES if f not in
                  ("duration_s", "tempo_ratio", "peak_velocity_dps")],
    "angles_only": [f for f in FEATURES if f not in
                    ("duration_s", "tempo_ratio", "peak_velocity_dps")],
    "trunk_plus_rom": ["rom_deg", "peak_flexion_deg", "peak_extension_deg",
                       "trunk_lean_mean_deg", "trunk_lean_max_deg",
                       "trunk_lean_range_deg"],
    "no_trunk": [f for f in FEATURES if not f.startswith("trunk_lean")],
}


def top_contributors(row: pd.Series, features: List[str], X: np.ndarray,
                     contrib: np.ndarray, score: float) -> str:
    parts = []
    for j in np.argsort(contrib)[::-1][:3]:
        if contrib[j] <= 0:
            continue
        raw = float(row[features[j]])
        direction = "high" if X[j] > 0 else "low"
        share = contrib[j] / score if score else 0.0
        parts.append(f"{PRETTY[features[j]]} {direction} ({raw:.1f}, {share:.0%})")
    return "; ".join(parts)


def run_subset(feats: List[str], good_tr: pd.DataFrame, good_te: pd.DataFrame,
               bad_fault: pd.DataFrame, bad_control: pd.DataFrame,
               target_fpr: float) -> Dict:
    scaler = StandardScaler().fit(good_tr[feats].to_numpy(float))
    model = MahalanobisModel().fit(scaler.transform(good_tr[feats].to_numpy(float)))

    def s(df: pd.DataFrame) -> np.ndarray:
        if df.empty:
            return np.array([])
        return model.score(scaler.transform(df[feats].to_numpy(float)))

    s_tr = s(good_tr)
    threshold = float(np.quantile(s_tr, 1.0 - target_fpr))
    s_te, s_bad, s_ctl = s(good_te), s(bad_fault), s(bad_control)

    def rate(v: np.ndarray):
        return None if v.size == 0 else float((v > threshold).mean())

    out: Dict = {
        "n_features": len(feats),
        "heldout_good_fpr": rate(s_te),
        "detection": rate(s_bad),
        "control_flag_rate": rate(s_ctl),
    }
    det, ctl = out["detection"], out["control_flag_rate"]
    out["margin"] = None if det is None or ctl is None else det - ctl

    if s_te.size and s_bad.size:
        from sklearn.metrics import roc_auc_score
        y = np.r_[np.zeros(len(s_te)), np.ones(len(s_bad))]
        out["auc"] = float(roc_auc_score(y, np.r_[s_te, s_bad]))
    else:
        out["auc"] = None

    trunk_faults = bad_fault[bad_fault["fault_type_code"] == "trunk_lean"].copy()
    insufficient = trunk_faults[trunk_faults["fault_direction"] == "insufficient"]
    out["n_insufficient"] = len(insufficient)
    out["n_flagged_insufficient"] = 0
    out["n_correct_direction"] = 0
    if not insufficient.empty:
        X = scaler.transform(insufficient[feats].to_numpy(float))
        scores = model.score(X)
        contrib = model.contributions(X)
        for i, (_, row) in enumerate(insufficient.iterrows()):
            if scores[i] <= threshold:
                continue
            out["n_flagged_insufficient"] += 1
            text = top_contributors(row, feats, X[i], contrib[i], scores[i]).lower()
            if any(f"{phrase} low" in text for phrase in TRUNK_PRETTY):
                out["n_correct_direction"] += 1
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--good-root", default=r"E:\G12\G12")
    ap.add_argument("--bad-root", default=None)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--exercise", default="lat_pulldown")
    ap.add_argument("--min-frontality", type=float, default=0.30)
    ap.add_argument("--max-frontality", type=float, default=1.40)
    ap.add_argument("--min-conf", type=float, default=0.55)
    ap.add_argument("--target-fpr", type=float, default=0.05)
    ap.add_argument("--train-frac", type=float, default=0.8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    good_root = Path(args.good_root)
    bad_root = Path(args.bad_root) if args.bad_root else good_root / "bad_run"
    manifest = Path(args.manifest) if args.manifest else \
        good_root / "data" / "recorded" / "validation_manifest.csv"

    # Mirror run_exercise() exactly: load all good reps first, then filter.
    good = load_reps(good_root, exclude_incorrect=True)
    good = good[good["exercise"] == args.exercise].copy()
    bad = load_reps(bad_root)
    bad = attach_manifest(bad, manifest, build_source_index(bad_root))
    bad = bad[bad["exercise"] == args.exercise].copy()
    good, _ = apply_gates(good, args.min_conf, args.min_frontality,
                          args.max_frontality)
    bad, _ = apply_gates(bad, args.min_conf, args.min_frontality,
                         args.max_frontality)
    train_v, _ = split_by_video(good["video_id"].tolist(), args.train_frac,
                                args.seed)
    good_tr = good[good["video_id"].isin(train_v)]
    good_te = good[~good["video_id"].isin(train_v)]
    bad_fault = bad[bad["fault_group"] == "fault"]
    bad_control = bad[bad["fault_group"] == "control"]

    rows = []
    for name, feats in SUBSETS.items():
        r = run_subset(feats, good_tr, good_te, bad_fault, bad_control,
                       args.target_fpr)
        r["subset"] = name
        rows.append(r)
    df = pd.DataFrame(rows).set_index("subset")
    print(df.to_string(float_format=lambda v: f"{v:.3f}"))

    if args.out:
        p = Path(args.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(p)
        print(f"written to {p}")


if __name__ == "__main__":
    main()
