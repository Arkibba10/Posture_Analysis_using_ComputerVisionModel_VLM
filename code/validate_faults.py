"""
validate_faults.py
The actual test of the reference band method.

Question it answers
-------------------
Your bands make a falsifiable prediction: a repetition with a given fault
should fall outside the band on the metric that describes that fault. This
script checks that prediction against the recorded incorrect-form videos.

It reports three things, in increasing order of usefulness:

  1. Flag rate      did the predicted metric actually fire, per fault type.
                    This is the headline pass/fail of the band method.

  2. Separation     how far apart the incorrect and reference populations sit
                    on each metric, as a median difference and Cohen's d.
                    A metric can carry real signal even when the p5/p95 band
                    is too wide to act on it, and that distinction matters:
                    "the metric is useless" and "the threshold is wrong" call
                    for completely different fixes.

  3. Best threshold the cut point that best separates the two populations,
                    by Youden's J (sensitivity + specificity - 1), with the
                    false positive rate it would cost on the reference set.
                    If this beats the p5/p95 edge, your band rule should be
                    re-derived from separation rather than from percentiles,
                    and you can say so with numbers.

Important: run the recorded videos into a SEPARATE project root, so the
incorrect-form repetitions never contaminate the reference bands built from
the dataset. This script then reads bands from one root and the incorrect
metrics from the other.

Usage
-----
python validate_faults.py ^
    --bands-root D:\\G12 ^
    --metrics-root D:\\G12\\work_bad ^
    --manifest D:\\G12\\data\\recorded\\validation_manifest.csv

python validate_faults.py ... --exercise squat     (one exercise only)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# Fault vocabulary -> the metric each fault is predicted to violate
# --------------------------------------------------------------------------
# `primary` is the prediction being tested. `also` are metrics that would be
# a reasonable secondary hit, counted separately so the headline number stays
# honest: a fault caught only by an unrelated metric is not a success.

FAULT_METRICS: Dict[str, Dict[str, object]] = {
    "partial_rom":          {"primary": "rom_deg",
                             "also": ["peak_flexion_deg"]},
    "trunk_lean":           {"primary": "trunk_lean_mean_deg",
                             "also": ["trunk_lean_max_deg"]},
    "body_wobble":          {"primary": "trunk_lean_range_deg",
                             "also": ["trunk_lean_max_deg", "peak_velocity_dps"]},
    "shoulder_swing":       {"primary": "shoulder_swing_range_deg",
                             "also": []},
    "incomplete_extension": {"primary": "peak_extension_deg",
                             "also": ["rom_deg"]},
    "not_measurable":       {"primary": None, "also": []},
}

SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    return SLUG_RE.sub("_", str(text).strip().lower()).strip("_")


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------


def load_bands(bands_root: Path, exercise: str) -> Optional[dict]:
    p = bands_root / "work" / "bands" / f"{exercise}_bands.json"
    if not p.exists():
        return None
    return json.loads(p.read_text())


def load_reference_reps(bands_root: Path, exercise: str) -> Optional[pd.DataFrame]:
    """The gated reference repetitions stage 3 accepted when building the band."""
    p = bands_root / "work" / "bands" / f"{exercise}_reps.csv"
    if not p.exists():
        return None
    return pd.read_csv(p)


def load_incorrect_reps(metrics_root: Path, exercise: Optional[str]) -> pd.DataFrame:
    base = metrics_root / "work" / "metrics"
    if not base.exists():
        raise SystemExit(f"No metrics found under {base}. Run stage 1 and 2 first.")
    frames = []
    for f in sorted(base.rglob("*.csv.gz")):
        if exercise and f.parent.name != exercise:
            continue
        marker = f.with_name(f.name + ".done")
        if not marker.exists():
            continue
        try:
            df = pd.read_csv(f)
        except Exception:
            continue
        if not df.empty:
            frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def load_manifest(path: Path) -> pd.DataFrame:
    m = pd.read_csv(path)
    required = {"filename", "fault_type_code"}
    missing = required - set(m.columns)
    if missing:
        raise SystemExit(f"Manifest is missing column(s): {sorted(missing)}")
    m["key"] = m["filename"].map(lambda s: slugify(Path(str(s)).stem))
    return m


def attach_manifest(reps: pd.DataFrame, manifest: pd.DataFrame) -> pd.DataFrame:
    """
    Match each repetition's video_id back to its manifest row.

    video_id looks like '<partition>__<exercise>__<file stem>', so the manifest
    key is the trailing component. Matching on suffix rather than on an exact
    split keeps this working if discover_videos ever appends a disambiguator.
    """
    keys = manifest.set_index("key")
    rows = []
    unmatched = set()
    for vid in reps["video_id"].unique():
        tail = str(vid).split("__")[-1]
        if tail in keys.index:
            rec = keys.loc[tail]
            if isinstance(rec, pd.DataFrame):
                rec = rec.iloc[0]
            rows.append({
                "video_id": vid,
                "fault_type_code": rec.get("fault_type_code"),
                "camera_view": rec.get("camera_view"),
                "performer_id": rec.get("performer_id"),
            })
        else:
            unmatched.add(vid)
            rows.append({"video_id": vid, "fault_type_code": None,
                         "camera_view": None, "performer_id": None})
    if unmatched:
        print(f"[warn] {len(unmatched)} video(s) had no manifest row:")
        for v in sorted(unmatched)[:10]:
            print(f"        {v}")
        if len(unmatched) > 10:
            print(f"        ... and {len(unmatched) - 10} more")
        print()
    return reps.merge(pd.DataFrame(rows), on="video_id", how="left")


# --------------------------------------------------------------------------
# Quality gates: identical to stage 3, so both sides are filtered the same way
# --------------------------------------------------------------------------


def apply_gates(df: pd.DataFrame, min_conf: float, min_front: float,
                max_front: float) -> Tuple[pd.DataFrame, Dict[str, int]]:
    reasons: Dict[str, int] = {}
    n = len(df)

    def drop(d: pd.DataFrame, mask: pd.Series, label: str) -> pd.DataFrame:
        removed = int((~mask).sum())
        if removed:
            reasons[label] = removed
        return d[mask]

    if "mean_kp_conf" in df.columns:
        df = drop(df, df["mean_kp_conf"] >= min_conf, f"mean_kp_conf < {min_conf}")
    if "frontality" in df.columns:
        df = drop(df, df["frontality"].between(min_front, max_front),
                  "viewpoint out of range")
    if "duration_s" in df.columns:
        df = drop(df, df["duration_s"].between(0.4, 12.0), "implausible duration")
    if "rom_deg" in df.columns:
        df = drop(df, df["rom_deg"] > 20.0, "range of motion under 20 deg")
    if "drive_valid_frac" in df.columns:
        df = drop(df, df["drive_valid_frac"] >= 0.6, "tracking coverage under 0.6")
    reasons["_kept"] = len(df)
    reasons["_before"] = n
    return df, reasons


# --------------------------------------------------------------------------
# Band evaluation
# --------------------------------------------------------------------------


def is_outside(value: float, band: dict) -> Optional[str]:
    """Return 'above', 'below', or None, honouring the band's check direction."""
    if band.get("insufficient_data") or band.get("p5") is None:
        return None
    if not np.isfinite(value):
        return None
    lo, hi = band["p5"], band["p95"]
    check = band.get("check", "two_sided")
    if check == "upper_only":
        return "above" if value > hi else None
    if check == "lower_only":
        return "below" if value < lo else None
    if value > hi:
        return "above"
    if value < lo:
        return "below"
    return None


def evaluate(reps: pd.DataFrame, bands: dict) -> pd.DataFrame:
    """One row per repetition, with which metrics fired and whether the
    fault's predicted metric was among them."""
    metrics = bands.get("metrics", {})
    out = []
    for _, r in reps.iterrows():
        fault = r.get("fault_type_code")
        spec = FAULT_METRICS.get(str(fault), {"primary": None, "also": []})
        primary = spec["primary"]
        also = list(spec["also"])

        fired: List[str] = []
        for m, b in metrics.items():
            if m not in r.index:
                continue
            v = r[m]
            if pd.isna(v):
                continue
            side = is_outside(float(v), b)
            if side:
                fired.append(m)

        out.append({
            "video_id": r["video_id"],
            "rep_index": r.get("rep_index"),
            "exercise": r.get("exercise"),
            "fault_type_code": fault,
            "camera_view": r.get("camera_view"),
            "performer_id": r.get("performer_id"),
            "predicted_metric": primary,
            "predicted_fired": bool(primary and primary in fired),
            "secondary_fired": bool(set(also) & set(fired)),
            "any_fired": bool(fired),
            "n_fired": len(fired),
            "metrics_fired": ",".join(sorted(fired)),
            **{m: r[m] for m in metrics if m in r.index},
        })
    return pd.DataFrame(out)


# --------------------------------------------------------------------------
# Separation analysis
# --------------------------------------------------------------------------


def cohens_d(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    na, nb = len(a), len(b)
    sp = np.sqrt(((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2))
    return float("nan") if sp == 0 else float((a.mean() - b.mean()) / sp)


def best_threshold(good: np.ndarray, bad: np.ndarray,
                   direction: str) -> Dict[str, float]:
    """
    Sweep every candidate cut point and keep the one maximising Youden's J.

    direction 'below' means a fault is a LOW value (partial range of motion),
    'above' means a fault is a HIGH value (excess trunk lean).
    """
    good = good[np.isfinite(good)]
    bad = bad[np.isfinite(bad)]
    if len(good) < 5 or len(bad) < 3:
        return {}

    candidates = np.unique(np.concatenate([good, bad]))
    best = {"j": -np.inf}
    for t in candidates:
        if direction == "below":
            tpr = float((bad < t).mean())      # faults correctly caught
            fpr = float((good < t).mean())     # reference reps wrongly flagged
        else:
            tpr = float((bad > t).mean())
            fpr = float((good > t).mean())
        j = tpr - fpr
        if j > best["j"]:
            best = {"j": j, "threshold": float(t), "sensitivity": tpr,
                    "false_positive_rate": fpr}
    best.pop("j", None)
    return {k: round(v, 4) for k, v in best.items()}


def direction_for(metric: str, bands: dict) -> str:
    check = bands["metrics"].get(metric, {}).get("check", "two_sided")
    if check == "lower_only":
        return "below"
    if check == "upper_only":
        return "above"
    return "below" if metric in ("rom_deg", "peak_extension_deg") else "above"


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------


def report(exercise: str, ev: pd.DataFrame, bad: pd.DataFrame,
           good: Optional[pd.DataFrame], bands: dict,
           gates: Dict[str, int], out_dir: Path) -> List[str]:
    lines: List[str] = [f"\n{'=' * 64}", f"  {exercise}", f"{'=' * 64}"]
    print(lines[-3]); print(lines[-2]); print(lines[-1])

    def emit(s: str = "") -> None:
        lines.append(s)
        print(s)

    emit(f"Incorrect-form repetitions: {gates['_before']} found, "
         f"{gates['_kept']} passed the quality gates.")
    for k, v in gates.items():
        if not k.startswith("_"):
            emit(f"  dropped, {k}: {v}")
    if good is not None:
        emit(f"Reference population: {len(good)} repetitions.")
    emit()

    # --- 1. flag rates ----------------------------------------------------
    emit("1. Did the predicted metric fire?")
    emit()
    emit(f"{'fault':<22}{'reps':>6}{'predicted':>11}{'secondary':>11}{'any':>8}")
    emit("-" * 58)
    rows = []
    for fault, grp in ev.groupby("fault_type_code", dropna=False):
        if str(fault) == "not_measurable" or pd.isna(fault):
            continue
        n = len(grp)
        pred = grp["predicted_fired"].mean()
        sec = grp["secondary_fired"].mean()
        any_ = grp["any_fired"].mean()
        emit(f"{str(fault):<22}{n:>6}{pred * 100:>10.0f}%{sec * 100:>10.0f}%{any_ * 100:>7.0f}%")
        rows.append({"fault": fault, "n": n, "predicted_rate": round(pred, 3),
                     "secondary_rate": round(sec, 3), "any_rate": round(any_, 3)})

    nm = ev[ev["fault_type_code"] == "not_measurable"]
    if len(nm):
        emit()
        emit(f"not_measurable: {len(nm)} reps, {nm['any_fired'].mean() * 100:.0f}% "
             f"flagged by some metric anyway.")
        emit("  (These have no metric that should catch them. A high rate here "
             "means the bands are firing for unrelated reasons.)")

    # --- 2. separation ----------------------------------------------------
    if good is None:
        emit("\n2. Separation: skipped, no reference repetitions file found.")
        return lines

    emit()
    emit("2. Separation between incorrect and reference populations")
    emit()
    emit(f"{'metric':<28}{'ref med':>10}{'bad med':>10}{'shift':>9}{'d':>8}")
    emit("-" * 65)
    sep_rows = []
    for m in bands["metrics"]:
        if m not in bad.columns or m not in good.columns:
            continue
        g = pd.to_numeric(good[m], errors="coerce").to_numpy(float)
        b = pd.to_numeric(bad[m], errors="coerce").to_numpy(float)
        g, b = g[np.isfinite(g)], b[np.isfinite(b)]
        if len(g) < 5 or len(b) < 3:
            continue
        gm, bm = float(np.median(g)), float(np.median(b))
        d = cohens_d(b, g)
        emit(f"{m:<28}{gm:>10.1f}{bm:>10.1f}{bm - gm:>+9.1f}{d:>8.2f}")
        sep_rows.append({"metric": m, "ref_median": round(gm, 2),
                         "bad_median": round(bm, 2), "shift": round(bm - gm, 2),
                         "cohens_d": round(d, 3) if np.isfinite(d) else None})
    emit()
    emit("  d is Cohen's d. |d| under 0.2 is negligible, 0.5 moderate, "
         "0.8 large.")
    emit("  A large |d| with a 0% flag rate above means the metric carries "
         "signal")
    emit("  but the p5/p95 edge is the wrong place to cut.")

    # --- 3. better thresholds --------------------------------------------
    emit()
    emit("3. Best achievable threshold per predicted metric")
    emit()
    emit(f"{'fault -> metric':<44}{'cut':>9}{'sens':>8}{'FPR':>7}")
    emit("-" * 68)
    thr_rows = []
    for fault, grp in ev.groupby("fault_type_code", dropna=False):
        if pd.isna(fault) or str(fault) == "not_measurable":
            continue
        metric = FAULT_METRICS.get(str(fault), {}).get("primary")
        if not metric or metric not in good.columns or metric not in grp.columns:
            continue
        g = pd.to_numeric(good[metric], errors="coerce").to_numpy(float)
        b = pd.to_numeric(grp[metric], errors="coerce").to_numpy(float)
        res = best_threshold(g, b, direction_for(metric, bands))
        if not res:
            continue
        band = bands["metrics"][metric]
        edge = band["p5"] if direction_for(metric, bands) == "below" else band["p95"]
        emit(f"{(str(fault) + ' -> ' + metric):<44}{res['threshold']:>9.1f}"
             f"{res['sensitivity'] * 100:>7.0f}%{res['false_positive_rate'] * 100:>6.0f}%")
        emit(f"{'    current band edge':<44}{edge:>9.1f}")
        thr_rows.append({"fault": fault, "metric": metric,
                         "best_threshold": res["threshold"],
                         "sensitivity": res["sensitivity"],
                         "false_positive_rate": res["false_positive_rate"],
                         "current_band_edge": edge})

    out_dir.mkdir(parents=True, exist_ok=True)
    if rows:
        pd.DataFrame(rows).to_csv(out_dir / f"{exercise}_flag_rates.csv", index=False)
    if sep_rows:
        pd.DataFrame(sep_rows).to_csv(out_dir / f"{exercise}_separation.csv", index=False)
    if thr_rows:
        pd.DataFrame(thr_rows).to_csv(out_dir / f"{exercise}_thresholds.csv", index=False)
    ev.to_csv(out_dir / f"{exercise}_per_rep.csv", index=False)
    return lines


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bands-root", required=True,
                    help="project root holding work/bands (the good-form run)")
    ap.add_argument("--metrics-root", required=True,
                    help="project root holding work/metrics for the recorded videos")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--exercise", default=None, help="slug, e.g. squat")
    ap.add_argument("--min-conf", type=float, default=0.55)
    ap.add_argument("--min-frontality", type=float, default=0.30)
    ap.add_argument("--max-frontality", type=float, default=1.40)
    args = ap.parse_args()

    bands_root = Path(args.bands_root)
    metrics_root = Path(args.metrics_root)
    manifest = load_manifest(Path(args.manifest))

    reps = load_incorrect_reps(metrics_root, args.exercise)
    if reps.empty:
        raise SystemExit("No incorrect-form repetitions found. "
                         "Did stage 1 and 2 run against the recorded folder?")
    reps = attach_manifest(reps, manifest)

    out_dir = bands_root / "work" / "validation"
    all_lines: List[str] = ["# Fault detection validation", ""]

    for exercise, grp in reps.groupby("exercise"):
        bands = load_bands(bands_root, exercise)
        if bands is None:
            print(f"[skip] {exercise}: no bands at "
                  f"{bands_root / 'work' / 'bands' / (exercise + '_bands.json')}")
            continue
        gated, gates = apply_gates(grp.copy(), args.min_conf,
                                   args.min_frontality, args.max_frontality)
        if gated.empty:
            print(f"[skip] {exercise}: no repetitions survived the quality gates "
                  f"({gates['_before']} before).")
            continue
        ev = evaluate(gated, bands)
        good = load_reference_reps(bands_root, exercise)
        all_lines += report(exercise, ev, gated, good, bands, gates, out_dir)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "validation_report.md").write_text("\n".join(all_lines))
    print(f"\nWritten to {out_dir}")


if __name__ == "__main__":
    main()