"""
train_form_oneclass.py
Learn what correct form looks like from good examples only, then flag
repetitions that fall outside it.

Why one class
-------------
Good and bad examples here come from different cameras, so a two-class
classifier would learn the camera rather than the posture. Training on good
examples alone removes that: the model never sees the other source during
fitting, so it cannot use it as a shortcut.

This also generalises the reference bands. A p5-p95 interval treats each
metric separately; a joint model captures how they relate. A deep squat with
some trunk lean can be fine while a shallow squat with the same lean is not,
and only a joint model can express that.

Three models are fitted and compared:

  mahalanobis      distance from the centre of the good distribution,
                   measured in units that account for how the metrics
                   co-vary. Its distance decomposes exactly per feature, so
                   every flag comes with a reason: which measurement drove
                   it. That decomposition is what the vision language model
                   receives as context.
  one_class_svm    a non-linear boundary around the good data. Can wrap
                   oddly shaped regions a distance cannot.
  isolation_forest isolates points by random splits. Robust, no distance
                   assumption, but gives no per-feature reason.

Reading the output
------------------
Three numbers, each meaning something different:

  FPR on held-out good    clean. The model never saw these videos.
  detection on bad        confounded upward, because those clips differ in
                          camera as well as in form.
  flag rate on control    repetitions whose fault no metric can measure.
                          They should mostly pass. Whatever fraction gets
                          flagged is the camera talking, not the posture,
                          and it is the floor under the detection number.

Report the three together. Detection alone would overstate the result.

Usage
-----
Defaults point at this project, so the short form is enough:

    python code/train_form_oneclass.py
    python code/train_form_oneclass.py --subset 6
    python code/train_form_oneclass.py --all-exercises

Equivalent explicit form:

    python code/train_form_oneclass.py ^
        --good-root E:\\G12\\G12 ^
        --bad-root  E:\\G12\\G12\\bad_run ^
        --manifest  E:\\G12\\G12\\data\\recorded\\validation_manifest.csv ^
        --exercise  barbell_biceps_curl

  --subset 6       fit on the 6 most populated good videos, for a quick check
  --target-fpr .10 loosen the threshold
  --all-exercises  run every exercise that has enough data
  --good-only      load no incorrect repetitions at all; report held-out FPR only

Outputs (under <good-root>/work/form_model/<exercise>/)
-------------------------------------------------------
  model_comparison.csv   one row per model: FPR, detection, control, AUC
  rep_explanations.csv   every scored rep with per-feature contributions
  flagged_reps.csv       flagged reps only, with the top contributing features
  rep_scores.csv         compact Mahalanobis score/flag table
  report.md              human-readable evaluation
  results.json           machine-readable evaluation
  score_distributions.png

  <good-root>/work/form_model/summary.csv and summary.json collect every
  exercise from an --all-exercises run.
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

import thesis_common as tc

# --------------------------------------------------------------------------
# Features
# --------------------------------------------------------------------------
# Every one of these is scale and position invariant: they are angles,
# durations and ratios, never pixel coordinates. That matters here, because
# anything carrying absolute image scale would encode the camera.

FEATURES = [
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

PRETTY = {
    "rom_deg": "range of motion",
    "peak_flexion_deg": "depth of flexion",
    "peak_extension_deg": "extension at the top",
    "trunk_lean_mean_deg": "average trunk lean",
    "trunk_lean_max_deg": "peak trunk lean",
    "trunk_lean_range_deg": "trunk movement during the rep",
    "shoulder_swing_range_deg": "shoulder swing",
    "duration_s": "repetition duration",
    "tempo_ratio": "up/down tempo balance",
    "peak_velocity_dps": "peak joint speed",
}

SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    return SLUG_RE.sub("_", str(text).strip().lower()).strip("_")


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------


def find_incorrect_video_ids(root: Path) -> set:
    """
    Video ids in this root whose Stage 1 source sits under recorded/incorrect.

    The good metrics tree can contain copies of the bad recordings if Stage 2
    was ever run over both sets into the same root. Those rows must never be
    treated as good examples.
    """
    base = Path(root) / "work" / "keypoints"
    ids = set()
    if not base.exists():
        return ids
    for marker in base.rglob("*.done"):
        try:
            meta = json.loads(marker.read_text())
        except Exception:
            continue
        src = str(meta.get("source_path", "")).replace("\\", "/").lower()
        if "recorded/incorrect" in src:
            vid = meta.get("video_id")
            if vid:
                ids.add(str(vid))
    return ids


def load_reps(root: Path, exercise: Optional[str] = None,
              exclude_incorrect: bool = False) -> pd.DataFrame:
    """Read every finished per-rep metrics file under <root>/work/metrics."""
    base = Path(root) / "work" / "metrics"
    if not base.exists():
        raise SystemExit(f"No metrics under {base}. Run stage 1 and stage 2 first.")
    frames = []
    unreadable = 0
    for f in sorted(base.rglob("*.csv.gz")):
        if exercise and f.parent.name != exercise:
            continue
        if not f.with_name(f.name + ".done").exists():
            continue
        try:
            df = pd.read_csv(f)
        except Exception:
            unreadable += 1
            continue
        if not df.empty:
            frames.append(df)
    if unreadable:
        print(f"[warn] skipped {unreadable} empty/unreadable metrics file(s) under {base}")
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if exclude_incorrect and not out.empty:
        bad_ids = find_incorrect_video_ids(root)
        leaked = out["video_id"].astype(str).isin(bad_ids)
        n = int(leaked.sum())
        if n:
            out = out[~leaked].reset_index(drop=True)
            print(f"[info] excluded {n} repetition(s) from {len(bad_ids)} "
                  f"incorrect-source video(s) wrongly present under {root}")
    return out


def build_source_index(root: Optional[Path]) -> Dict[str, str]:
    """
    Map video_id -> original filename using the Stage 1 keypoint markers.

    The metrics markers only carry the slugged video_id. Stage 1 also records
    `source_path`, which lets us match manifest filenames exactly instead of
    relying on slugged stems (important for names such as Deadlift.mp4 and
    Deadlift_.mp4, which otherwise collide).
    """
    if root is None:
        return {}
    base = Path(root) / "work" / "keypoints"
    if not base.exists():
        return {}
    index: Dict[str, str] = {}
    for marker in base.rglob("*.done"):
        try:
            meta = json.loads(marker.read_text())
        except Exception:
            continue
        vid = meta.get("video_id")
        src = meta.get("source_path")
        if vid and src:
            index[str(vid)] = Path(str(src)).name
    return index


TRUNK_PRETTY = ("average trunk lean", "peak trunk lean",
                "trunk movement during the rep")


def trunk_lean_direction(text: object) -> str:
    """Recover lean direction from the free-text manifest reason.

    The manifest puts opposite faults under one `trunk_lean` code: leaning too
    far back and not leaning back far enough. The unsigned trunk angle cannot
    tell them apart on its own, so the direction has to come from the label
    before attribution can be tested honestly.
    """
    t = str(text or "").lower()
    if re.search(r"too much|excessive|way too much|lean(?:ing)? back (?:too far|too much)|over.?lean", t):
        return "excess"
    if re.search(r"should be more lean|should be more leaned|not lean(?:ing)? [a-z ]*enough|more leaned back|lean back more|insufficient", t):
        return "insufficient"
    return "unknown"


def attach_manifest(reps: pd.DataFrame, manifest_path: Optional[Path],
                    source_index: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    """
    Bring each bad repetition its fault label from the manifest CSV and put it
    into one of three evaluation groups:

      fault       a real, measurable fault code
      control     fault_type_code == not_measurable (camera/source control)
      unlabeled   no manifest row, or a blank fault code; excluded from rates

    For `trunk_lean` faults also attaches `fault_direction` (excess /
    insufficient / unknown), recovered from the free-text reason. Detection
    can then be reported separately from directional attribution.

    The old version treated blank codes as faults. That inflates detection,
    so blank/unmatched rows are now kept in the frame but excluded from both
    the fault and control denominators.
    """
    reps = reps.copy()
    reps["fault_type_code"] = None
    reps["fault_group"] = "unlabeled"
    source_index = source_index or {}

    if manifest_path is None or not Path(manifest_path).exists():
        print(f"[warn] No manifest at {manifest_path}. "
              "Every bad repetition will be treated as a fault, with no "
              "domain control.")
        reps["fault_group"] = "fault"
        reps["fault_direction"] = None
        return reps

    m = pd.read_csv(manifest_path)
    if "fault_type_code" not in m.columns or "filename" not in m.columns:
        print("[warn] Manifest has no filename/fault_type_code column; "
              "no domain control.")
        reps["fault_group"] = "fault"
        reps["fault_direction"] = None
        return reps

    m["code"] = m["fault_type_code"].fillna("").astype(str).str.strip().str.lower()
    m["key"] = m["filename"].map(lambda s: slugify(Path(str(s)).stem))
    reason_col = "fault_type" if "fault_type" in m.columns else None
    m["reason"] = m[reason_col].fillna("").astype(str) if reason_col else ""
    by_filename = {
        str(f).strip().lower(): c
        for f, c in zip(m["filename"], m["code"])
    }
    by_filename_text = {
        str(f).strip().lower(): r
        for f, r in zip(m["filename"], m["reason"])
    }
    by_key: Dict[str, set] = {}
    by_key_text: Dict[str, set] = {}
    for key, code, reason in zip(m["key"], m["code"], m["reason"]):
        by_key.setdefault(key, set()).add(code)
        by_key_text.setdefault(key, set()).add(reason)

    codes: List[Optional[str]] = []
    groups: List[str] = []
    directions: List[Optional[str]] = []
    unmatched = set()
    for vid in reps["video_id"]:
        vid_s = str(vid)
        src_name = source_index.get(vid_s)
        code: Optional[str] = None
        label_text = ""

        # 1. Exact original filename from the Stage 1 marker.
        if src_name:
            code = by_filename.get(src_name.lower())
            label_text = by_filename_text.get(src_name.lower(), "")
        # 2. Fall back to the slugged video_id tail, but only if unambiguous.
        if code is None:
            tail = vid_s.split("__")[-1]
            candidates = by_key.get(tail)
            if candidates and len(candidates) == 1:
                code = next(iter(candidates))
                texts = by_key_text.get(tail, set())
                if len(texts) == 1:
                    label_text = next(iter(texts))

        if code is None or code == "":
            codes.append(None)
            groups.append("unlabeled")
            directions.append(None)
            if code is None:
                unmatched.add(vid_s)
        elif code == "not_measurable":
            codes.append(code)
            groups.append("control")
            directions.append(None)
        else:
            codes.append(code)
            groups.append("fault")
            directions.append(trunk_lean_direction(label_text)
                              if code == "trunk_lean" else None)

    reps["fault_type_code"] = codes
    reps["fault_group"] = groups
    reps["fault_direction"] = directions
    counts = pd.Series(groups).value_counts().to_dict()
    print(f"  manifest groups: fault={counts.get('fault', 0)}, "
          f"control={counts.get('control', 0)}, "
          f"unlabeled={counts.get('unlabeled', 0)}")
    dir_counts = pd.Series([d for d in directions if d]).value_counts().to_dict()
    if dir_counts:
        print("  trunk-lean directions: " + ", ".join(
            f"{k}={v}" for k, v in sorted(dir_counts.items())))
    if unmatched:
        print(f"[warn] {len(unmatched)} bad video(s) had no manifest row; "
              "their repetitions are excluded from fault/control rates.")
    return reps


def apply_gates(df: pd.DataFrame, min_conf: float, min_front: float,
                max_front: float,
                allow_missing_frontality: bool = False) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """The same quality gates stage 3 uses, so both sides are filtered alike."""
    reasons: Dict[str, int] = {"_before": len(df)}

    def drop(d: pd.DataFrame, mask: pd.Series, label: str) -> pd.DataFrame:
        n = int((~mask).sum())
        if n:
            reasons[label] = n
        return d[mask]

    if "mean_kp_conf" in df.columns:
        df = drop(df, df["mean_kp_conf"] >= min_conf, f"keypoint confidence < {min_conf}")
    if "frontality" in df.columns:
        frontality_ok = df["frontality"].between(min_front, max_front)
        if allow_missing_frontality:
            # Missing means "not recorded by this Stage 2 version", not a bad
            # viewpoint. It is treated the same way as blank drive_valid_frac.
            frontality_ok = frontality_ok | df["frontality"].isna()
        df = drop(df, frontality_ok, "viewpoint out of range")
    if "duration_s" in df.columns:
        df = drop(df, df["duration_s"].between(0.4, 12.0), "implausible duration")
    if "rom_deg" in df.columns:
        df = drop(df, df["rom_deg"] > 20.0, "range of motion under 20 deg")
    if "drive_valid_frac" in df.columns:
        # Older Stage 2 outputs predate this column and leave it blank. A
        # missing value means "not recorded", not "bad", so it must pass.
        # Without this, 190 of 214 curl reps are dropped for no reason.
        v = pd.to_numeric(df["drive_valid_frac"], errors="coerce")
        df = drop(df, v.isna() | (v >= 0.6), "tracking coverage under 0.6")

    df = drop(df, df[FEATURES].notna().all(axis=1), "missing feature value")
    reasons["_kept"] = len(df)
    return df, reasons


# --------------------------------------------------------------------------
# Splitting
# --------------------------------------------------------------------------


def split_by_video(videos: List[str], train_frac: float,
                   seed: int) -> Tuple[set, set]:
    """
    80:20 at the VIDEO level.

    Repetitions from one clip share a performer, a camera and a technique, so
    splitting by repetition would put near-siblings on both sides and make the
    false positive rate look better than it is.
    """
    rng = np.random.default_rng(seed)
    vids = sorted(set(videos))
    rng.shuffle(vids)
    n_train = max(1, int(round(len(vids) * train_frac)))
    if n_train >= len(vids):
        n_train = len(vids) - 1
    return set(vids[:n_train]), set(vids[n_train:])


# --------------------------------------------------------------------------
# Models
# --------------------------------------------------------------------------


class MahalanobisModel:
    """
    Distance from the centre of the good distribution, in units that account
    for how the metrics co-vary. Ledoit-Wolf shrinkage keeps the covariance
    invertible when there are few repetitions relative to features.
    """

    name = "mahalanobis"
    explains = True

    def __init__(self) -> None:
        self.mu: Optional[np.ndarray] = None
        self.prec: Optional[np.ndarray] = None

    def fit(self, X: np.ndarray) -> "MahalanobisModel":
        from sklearn.covariance import LedoitWolf
        lw = LedoitWolf().fit(X)
        self.mu = X.mean(axis=0)
        self.prec = lw.precision_
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        """Squared distance. Higher means more unusual."""
        d = X - self.mu
        return np.einsum("ij,jk,ik->i", d, self.prec, d)

    def contributions(self, X: np.ndarray) -> np.ndarray:
        """
        Per-feature share of the distance. These sum exactly to the score,
        so a flag always carries a reason: which measurement drove it.
        """
        d = X - self.mu
        return d * (d @ self.prec)


class OCSVMModel:
    name = "one_class_svm"
    explains = False

    def __init__(self, nu: float = 0.1) -> None:
        self.nu = nu
        self.model = None

    def fit(self, X: np.ndarray) -> "OCSVMModel":
        from sklearn.svm import OneClassSVM
        self.model = OneClassSVM(kernel="rbf", gamma="scale", nu=self.nu).fit(X)
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        return -self.model.decision_function(X)


class IForestModel:
    name = "isolation_forest"
    explains = False

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.model = None

    def fit(self, X: np.ndarray) -> "IForestModel":
        from sklearn.ensemble import IsolationForest
        self.model = IsolationForest(
            n_estimators=300, contamination="auto", random_state=self.seed
        ).fit(X)
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        return -self.model.score_samples(X)


# --------------------------------------------------------------------------
# Evaluation
# --------------------------------------------------------------------------


def evaluate_model(model, scaler, good_tr: pd.DataFrame, good_te: pd.DataFrame,
                   bad_fault: pd.DataFrame, bad_control: pd.DataFrame,
                   target_fpr: float) -> Dict:
    """
    Calibrate on the TRAINING good repetitions, then measure on everything.

    The threshold is the quantile of training scores that leaves `target_fpr`
    of them outside. The held-out good set then tells you whether that
    calibration held on videos the model never saw.
    """
    def S(df: pd.DataFrame) -> np.ndarray:
        if df.empty:
            return np.array([])
        return model.score(scaler.transform(df[FEATURES].to_numpy(float)))

    s_tr = model.score(scaler.transform(good_tr[FEATURES].to_numpy(float)))
    threshold = float(np.quantile(s_tr, 1.0 - target_fpr))

    s_te, s_bad, s_ctl = S(good_te), S(bad_fault), S(bad_control)

    def rate(s: np.ndarray) -> Optional[float]:
        return None if s.size == 0 else float((s > threshold).mean())

    out = {
        "model": model.name,
        "threshold": round(threshold, 4),
        "train_fpr": round(float((s_tr > threshold).mean()), 4),
        "heldout_good_fpr": rate(s_te),
        "bad_detection": rate(s_bad),
        "control_flag_rate": rate(s_ctl),
        "n_train": len(good_tr),
        "n_heldout_good": len(good_te),
        "n_bad": len(bad_fault),
        "n_control": len(bad_control),
    }

    # Attributable margin: how much of the detection rate survives after
    # subtracting the rate at which the model flags repetitions whose fault
    # no metric can measure. A crude bound, but an honest one.
    if out["bad_detection"] is not None and out["control_flag_rate"] is not None:
        out["attributable_margin"] = round(
            out["bad_detection"] - out["control_flag_rate"], 4)
    else:
        out["attributable_margin"] = None

    # AUC separates held-out good from bad without depending on a threshold.
    if s_te.size and s_bad.size:
        from sklearn.metrics import roc_auc_score
        y = np.r_[np.zeros(len(s_te)), np.ones(len(s_bad))]
        out["auc_good_vs_bad"] = round(float(roc_auc_score(y, np.r_[s_te, s_bad])), 4)
    else:
        out["auc_good_vs_bad"] = None

    out["_scores"] = {"train": s_tr, "heldout": s_te, "bad": s_bad, "control": s_ctl}
    return out


def explain_reps(model: MahalanobisModel, scaler, df: pd.DataFrame,
                 threshold: float, top_n: int = 3) -> pd.DataFrame:
    """
    Score every repetition and decompose its Mahalanobis distance per feature.

    The distance is a sum of per-feature terms, so each row carries an exact
    numeric contribution for every feature (`contrib_<feature>`), the fraction
    of the score each one accounts for, and a short human-readable summary of
    the top contributors. The signed contributions sum to the score.
    """
    if df.empty:
        return pd.DataFrame()
    X = scaler.transform(df[FEATURES].to_numpy(float))
    scores = model.score(X)
    contrib = model.contributions(X)

    out = df.copy()
    out["score"] = scores
    out["flagged"] = scores > threshold
    if "fault_group" not in out.columns:
        out["fault_group"] = "good"

    for j, feat in enumerate(FEATURES):
        out[f"contrib_{feat}"] = contrib[:, j]
        denom = np.where(scores > 0, scores, np.nan)
        out[f"share_{feat}"] = contrib[:, j] / denom

    def summarise(i: int) -> str:
        order = np.argsort(contrib[i])[::-1][:top_n]
        parts = []
        for j in order:
            if contrib[i, j] <= 0:
                continue
            raw = float(df.iloc[i][FEATURES[j]])
            direction = "high" if X[i, j] > 0 else "low"
            share = contrib[i, j] / scores[i] if scores[i] else 0.0
            parts.append(f"{PRETTY[FEATURES[j]]} {direction} "
                         f"({raw:.1f}, {share * 100:.0f}%)")
        return "; ".join(parts)

    out["top_contributors"] = [summarise(i) for i in range(len(df))]
    top_idx = np.argsort(contrib, axis=1)[:, ::-1][:, 0]
    out["top_feature"] = [FEATURES[j] for j in top_idx]
    out["top_feature_pretty"] = [PRETTY[FEATURES[j]] for j in top_idx]
    return out


def attribution_summary(explanations: pd.DataFrame) -> pd.DataFrame:
    """Check the explanation of a flag, separately from the flag itself.

    Detection asks 'was the rep unusual?'. Attribution asks 'did the rep
    deviate in the direction the label claims?'. For trunk lean those are not
    the same question: an unsigned trunk angle can flag a rep for flexion or
    tempo even when the labelled fault was lean direction. Credit is given
    only when a trunk-feature appears in the top three contributors with the
    expected direction.
    """
    if explanations.empty or "fault_direction" not in explanations.columns:
        return pd.DataFrame()
    trunk = explanations[
        (explanations["fault_type_code"] == "trunk_lean")
        & (explanations["fault_group"] == "fault")
    ].copy()
    if trunk.empty:
        return pd.DataFrame()

    rows = []
    for direction in ("excess", "insufficient", "unknown", "all"):
        sub = trunk if direction == "all" else \
            trunk[trunk["fault_direction"] == direction]
        if sub.empty:
            continue
        flagged = sub[sub["flagged"]]
        expected = "high" if direction == "excess" else "low"
        hits = 0
        for _, r in flagged.iterrows():
            text = str(r.get("top_contributors", "")).lower()
            if direction == "all":
                ok = any(phrase in text for phrase in TRUNK_PRETTY)
            else:
                ok = any(f"{phrase} {expected}" in text
                         for phrase in TRUNK_PRETTY)
            hits += int(ok)
        n, nf = len(sub), len(flagged)
        rows.append({
            "direction": direction,
            "n_reps": n,
            "n_flagged": nf,
            "n_correct_direction": hits,
            "detection": round(nf / n, 4) if n else None,
            "attribution_given_flag": round(hits / nf, 4) if nf else None,
            "attribution_of_all_faults": round(hits / n, 4) if n else None,
        })
    return pd.DataFrame(rows)


def plot_scores(results: List[Dict], out_png: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = len(results)
    fig, axes = plt.subplots(1, n, figsize=(5.2 * n, 4), squeeze=False)
    for ax, r in zip(axes[0], results):
        s = r["_scores"]
        sets = [("held-out good", s["heldout"], "#4C72B0"),
                ("recorded bad", s["bad"], "#C44E52"),
                ("control", s["control"], "#8172B2")]
        data = [(lbl, v, c) for lbl, v, c in sets if v.size]
        if data:
            ax.hist([v for _, v, _ in data], bins=18, stacked=False,
                    label=[l for l, _, _ in data],
                    color=[c for _, _, c in data], alpha=0.75)
        ax.axvline(r["threshold"], color="black", ls="--", lw=1.2,
                   label="threshold")
        ax.set_title(r["model"], fontsize=11)
        ax.set_xlabel("anomaly score")
        ax.legend(fontsize=8)
    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------


def write_report(exercise: str, results: List[Dict], gates_good: Dict,
                 gates_bad: Dict, n_videos: Dict, flags: pd.DataFrame,
                 cfg: Dict, out_md: Path, good_only: bool = False) -> None:
    L: List[str] = [
        f"# Form anomaly detection: {exercise}", "",
        "Trained on correct-form repetitions only. The model learns the shape "
        "of normal execution and scores how far a new repetition sits from it. "
        "No incorrect example was used in fitting, so the model cannot have "
        "learned to recognise the source of the footage instead of the "
        "posture.", "",
        "## Data", "",
        f"- Good videos: {n_videos['good']} "
        f"({n_videos['good_train']} train, {n_videos['good_test']} held out), "
        f"split 80:20 by video",
        f"- Good repetitions: {gates_good['_kept']} kept of {gates_good['_before']}",
    ]
    if good_only:
        L.append("- Incorrect repetitions: none loaded (good-only run)")
    else:
        L.append(
            f"- Incorrect repetitions: {gates_bad['_kept']} kept of {gates_bad['_before']} "
            f"({n_videos['bad_fault']} measurable fault, "
            f"{n_videos['bad_control']} not-measurable control, "
            f"{n_videos['bad_unlabeled']} unlabeled/excluded)")
    L += ["", "Repetitions removed by quality gate:"]
    for k, v in gates_good.items():
        if not k.startswith("_"):
            L.append(f"- good, {k}: {v}")
    if not good_only:
        for k, v in gates_bad.items():
            if not k.startswith("_"):
                L.append(f"- incorrect, {k}: {v}")

    L += [
        "", "## Results", "",
        f"Threshold calibrated to flag {cfg['target_fpr'] * 100:.0f} percent "
        "of the training repetitions.", "",
        "| Model | Held-out good FPR | Bad detection | Control flag rate | "
        "Attributable margin | AUC |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    def pct(v: Optional[float]) -> str:
        return "n/a" if v is None else f"{v * 100:.1f}%"

    for r in results:
        L.append(f"| {r['model']} | {pct(r['heldout_good_fpr'])} | "
                 f"{pct(r['bad_detection'])} | {pct(r['control_flag_rate'])} | "
                 f"{pct(r['attributable_margin'])} | "
                 f"{'n/a' if r['auc_good_vs_bad'] is None else r['auc_good_vs_bad']} |")

    if good_only:
        L += ["", "> Good-only run: no incorrect repetitions were loaded or "
              "scored. Held-out good FPR is the only result; detection, "
              "control and AUC are not defined."]
    elif n_videos.get("bad_control", 0) == 0:
        L += ["", "> No not-measurable control repetitions survived the quality "
              "gate for this exercise, so the camera/source confound cannot be "
              "estimated here. Treat bad detection as unadjusted."]
    if not good_only and n_videos.get("bad_fault", 0) == 0:
        L += ["", "> No measurable-fault repetitions were available for this "
              "exercise, so detection and AUC are not defined."]

    L += ["", "### How to read these", "",
          "**Held-out good FPR** is the only clean number. Those videos were "
          "never seen in fitting and come from the same source as the training "
          "data, so this is the model's genuine false alarm rate."]
    if not good_only:
        L += ["",
              "**Bad detection** is confounded upward. The incorrect clips differ "
              "from the training data in camera, performer and setting as well as "
              "in form, so part of any separation comes from those differences "
              "rather than from posture.", "",
              "**Control flag rate** measures that confound directly. Those "
              "repetitions carry faults no metric in this feature set can detect, "
              "so on form alone they ought to pass. Whatever fraction is flagged "
              "is attributable to the change of source.", "",
              "**Attributable margin** is detection minus control. It is a crude "
              "lower bound on what the model is catching because of posture. A "
              "margin near zero means the model is separating cameras, not form.", "",
              "**AUC** is threshold free: the chance that a randomly chosen "
              "incorrect repetition scores higher than a randomly chosen good one. "
              "It carries the same confound as detection."]

    if not flags.empty:
        has_label = "fault_type_code" in flags.columns
        L += ["", "## Why repetitions were flagged", "",
              "The Mahalanobis distance decomposes exactly across features, so "
              "each flag names the measurements responsible. This is what the "
              "vision language model receives as context.", ""]
        if has_label:
            L += ["| Video | Rep | Labelled fault | Score | Main contributors |",
                  "|---|---:|---|---:|---|"]
        else:
            L += ["| Video | Rep | Score | Main contributors |",
                  "|---|---:|---:|---|"]
        for _, r in flags.head(25).iterrows():
            if has_label:
                L.append(f"| {r['video_id']} | {r['rep_index']} | "
                         f"{r['fault_type_code']} | {r['score']:.3f} | "
                         f"{r['top_contributors']} |")
            else:
                L.append(f"| {r['video_id']} | {r['rep_index']} | "
                         f"{r['score']:.3f} | {r['top_contributors']} |")
        if len(flags) > 25:
            L.append(f"\n({len(flags)} flagged in total; first 25 shown. "
                     "The full list is in the CSV.)")

    if good_only:
        L += ["", "## Limitation", "",
              "Only correct-form videos were used, by request. The held-out FPR "
              "says how often clean repetitions are flagged, but with no "
              "incorrect set loaded there is no measurement of detection and "
              "no estimate of the camera/source confound.", "",
              "## Features used", ""]
    else:
        L += ["", "## Limitation", "",
              "Correct and incorrect examples come from different sources. The "
              "one-class design keeps that out of the fitting, but it cannot be "
              "removed from the evaluation. A held-out set of incorrect "
              "repetitions filmed under the same conditions as the training data "
              "would close the gap; until then the attributable margin is the "
              "honest figure to quote.",
              "", "## Features used", ""]
    for f in FEATURES:
        L.append(f"- `{f}` — {PRETTY[f]}")
    L += ["", "All of these are angles, durations or ratios. None carries "
              "absolute image scale, so none can encode camera distance or "
              "frame size directly."]

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(L), encoding="utf-8")


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------


def run_exercise(exercise: str, good_all: pd.DataFrame, bad_all: pd.DataFrame,
                 args, out_root: Path) -> Optional[List[Dict]]:
    from sklearn.preprocessing import StandardScaler

    good = good_all[good_all["exercise"] == exercise].copy()
    bad = bad_all[bad_all["exercise"] == exercise].copy() if not bad_all.empty \
        else pd.DataFrame(columns=good.columns)

    allow_missing_front = getattr(args, "allow_missing_frontality", False)
    if getattr(args, "view_gate", "per_exercise") == "uniform":
        min_front, max_front = args.min_frontality, args.max_frontality
    else:
        min_front, max_front = tc.frontality_bounds(
            exercise, (args.min_frontality, args.max_frontality))
    print(f"  viewpoint gate: frontality in [{min_front:g}, {max_front:g}]"
          + (" (side view allowed)" if min_front < args.min_frontality else ""))
    good, gates_good = apply_gates(good, args.min_conf, min_front, max_front,
                                   allow_missing_front)
    bad, gates_bad = apply_gates(bad, args.min_conf, min_front, max_front,
                                 allow_missing_front) \
        if not bad.empty else (bad, {"_before": 0, "_kept": 0})

    if len(good) < args.min_reps:
        print(f"[skip] {exercise}: only {len(good)} good repetitions "
              f"after gating, need {args.min_reps}.")
        return None

    videos = good["video_id"].tolist()
    train_v, test_v = split_by_video(videos, args.train_frac, args.seed)

    if args.subset:
        # A plain "first N" list often lands on one-rep clips, which cannot
        # calibrate a 10-feature covariance. Pick the N most-populated videos
        # instead so the smoke test still exercises every model.
        counts = good[good["video_id"].isin(train_v)]["video_id"].value_counts()
        keep = counts.head(args.subset).index.tolist()
        train_v = set(keep)
        print(f"  [subset] fitting on {len(train_v)} good videos "
              f"({counts.head(args.subset).sum()} reps) only")

    good_tr = good[good["video_id"].isin(train_v)]
    good_te = good[good["video_id"].isin(test_v)]

    if len(good_tr) < (3 if args.subset else args.min_reps // 2):
        print(f"[skip] {exercise}: training split too small ({len(good_tr)} reps).")
        return None

    control_codes = {"not_measurable"}
    if "fault_group" in bad.columns:
        bad_control = bad[bad["fault_group"] == "control"]
        bad_fault = bad[bad["fault_group"] == "fault"]
        bad_unlabeled = bad[bad["fault_group"] == "unlabeled"]
    elif "fault_type_code" in bad.columns:
        bad_control = bad[bad["fault_type_code"].isin(control_codes)]
        bad_fault = bad[~bad["fault_type_code"].isin(control_codes)]
        bad_unlabeled = bad.iloc[0:0]
    else:
        bad_control = bad.iloc[0:0]
        bad_fault = bad
        bad_unlabeled = bad.iloc[0:0]

    print(f"\n=== {exercise} ===")
    print(f"  good: {len(good)} reps from {good['video_id'].nunique()} videos "
          f"({len(good_tr)} train / {len(good_te)} held out)")
    if args.good_only:
        print("  incorrect: none (good-only run)")
    else:
        print(f"  incorrect: {len(bad_fault)} fault reps, "
              f"{len(bad_control)} control reps, "
              f"{len(bad_unlabeled)} unlabeled (excluded from rates)")

    scaler = StandardScaler().fit(good_tr[FEATURES].to_numpy(float))
    Xtr = scaler.transform(good_tr[FEATURES].to_numpy(float))

    models = [MahalanobisModel(), OCSVMModel(nu=args.target_fpr),
              IForestModel(seed=args.seed)]
    results = []
    for m in models:
        m.fit(Xtr)
        results.append(evaluate_model(m, scaler, good_tr, good_te,
                                      bad_fault, bad_control, args.target_fpr))

    hdr = f"  {'model':<18}{'good FPR':>10}{'detect':>9}{'control':>9}{'margin':>9}{'AUC':>7}"
    print(hdr)
    print("  " + "-" * (len(hdr) - 2))
    for r in results:
        def p(v):
            return "  n/a" if v is None else f"{v * 100:5.1f}%"
        auc = "  n/a" if r["auc_good_vs_bad"] is None else f"{r['auc_good_vs_bad']:.3f}"
        print(f"  {r['model']:<18}{p(r['heldout_good_fpr']):>10}"
              f"{p(r['bad_detection']):>9}{p(r['control_flag_rate']):>9}"
              f"{p(r['attributable_margin']):>9}{auc:>7}")

    out_dir = out_root / exercise
    out_dir.mkdir(parents=True, exist_ok=True)

    maha = results[0]
    explain_target = good if args.good_only else bad
    explanations = explain_reps(models[0], scaler, explain_target, maha["threshold"])
    if not explanations.empty:
        explanations.to_csv(out_dir / "rep_explanations.csv", index=False)
        flagged = explanations[explanations["flagged"]].copy()
        keep = [c for c in ("video_id", "rep_index", "fault_type_code",
                            "fault_direction", "fault_group", "score",
                            "top_feature_pretty", "top_contributors")
                if c in flagged.columns]
        flagged[keep].to_csv(out_dir / "flagged_reps.csv", index=False)
    else:
        flagged = pd.DataFrame()

    attrib = attribution_summary(explanations)
    if not attrib.empty:
        attrib.to_csv(out_dir / "attribution_summary.csv", index=False)
        lines = ["# Trunk-lean attribution check", "",
                 "Detection and attribution are reported separately. A flag is "
                 "credited only if a trunk-lean feature appears in the top "
                 "three contributors with the direction the manifest label "
                 "claims.", "", attrib.to_string(index=False), ""]
        (out_dir / "attribution.md").write_text("\n".join(lines),
                                                encoding="utf-8")
        print("  trunk-lean attribution (detection vs explanation):")
        for _, r in attrib.iterrows():
            print(f"    {str(r['direction']):<12} flagged "
                  f"{int(r['n_flagged'])}/{int(r['n_reps'])}, "
                  f"correct direction "
                  f"{int(r['n_correct_direction'])}/{int(r['n_flagged'])}")

    comparison = pd.DataFrame(
        [{k: v for k, v in r.items() if k != "_scores"} for r in results])
    comparison.insert(0, "exercise", exercise)
    comparison["n_unlabeled"] = len(bad_unlabeled)
    comparison.to_csv(out_dir / "model_comparison.csv", index=False)

    scored = []
    for label, df in (("good_train", good_tr), ("good_heldout", good_te),
                      ("bad_fault", bad_fault), ("bad_control", bad_control),
                      ("bad_unlabeled", bad_unlabeled)):
        if df.empty:
            continue
        d = df[["video_id", "rep_index"] + FEATURES].copy()
        d["set"] = label
        d["score"] = models[0].score(scaler.transform(df[FEATURES].to_numpy(float)))
        d["flagged"] = d["score"] > maha["threshold"]
        scored.append(d)
    if scored:
        pd.concat(scored, ignore_index=True).to_csv(
            out_dir / "rep_scores.csv", index=False)

    plot_scores(results, out_dir / "score_distributions.png")
    write_report(exercise, results, gates_good, gates_bad,
                 {"good": good["video_id"].nunique(),
                  "good_train": len(train_v), "good_test": len(test_v),
                  "bad_fault": len(bad_fault), "bad_control": len(bad_control),
                  "bad_unlabeled": len(bad_unlabeled)},
                 flagged, vars(args), out_dir / "report.md",
                 good_only=args.good_only)

    clean = []
    for r in results:
        d = {k: v for k, v in r.items() if k != "_scores"}
        d["n_unlabeled"] = len(bad_unlabeled)
        clean.append(d)
    (out_dir / "results.json").write_text(json.dumps(clean, indent=2), encoding="utf-8")
    print(f"  written to {out_dir}")
    return clean


def main() -> None:
    default_root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--good-root", default=str(default_root),
                    help="project root whose work/metrics holds the correct-form reps "
                         "(default: this project)")
    ap.add_argument("--bad-root", default=None,
                    help="project root whose work/metrics holds the incorrect reps "
                         "(default: <good-root>/bad_run)")
    ap.add_argument("--good-only", action="store_true",
                    help="never load or score incorrect repetitions; evaluate only "
                         "the held-out good split")
    ap.add_argument("--manifest", default=None,
                    help="validation_manifest.csv, for fault labels and the control set "
                         "(default: <good-root>/data/recorded/validation_manifest.csv)")
    ap.add_argument("--exercise", default="barbell_biceps_curl")
    ap.add_argument("--all-exercises", action="store_true")
    ap.add_argument("--out", default=None, help="defaults to <good-root>/work/form_model")
    ap.add_argument("--subset", type=int, default=None,
                    help="fit on only the N most populated good videos, for a quick check")
    ap.add_argument("--train-frac", type=float, default=0.8)
    ap.add_argument("--target-fpr", type=float, default=0.05)
    ap.add_argument("--min-reps", type=int, default=30)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-conf", type=float, default=0.55)
    ap.add_argument("--min-frontality", type=float, default=0.30)
    ap.add_argument("--max-frontality", type=float, default=1.40)
    ap.add_argument("--view-gate", choices=("per_exercise", "uniform"),
                    default="per_exercise",
                    help="per_exercise accepts side views for squat, deadlift "
                         "and push-up (the diagnostic view for those lifts); "
                         "uniform applies one band to every movement")
    ap.add_argument("--allow-missing-frontality", action="store_true",
                    help="treat unrecorded frontality as pass, not as a bad viewpoint")
    ap.add_argument("--feature-set", choices=("full", "no_trunk"), default="full",
                    help="no_trunk removes trunk/shoulder columns when Stage 2 could not record them")
    args = ap.parse_args()

    global FEATURES
    if args.feature_set == "no_trunk":
        FEATURES = [f for f in FEATURES if f not in (
            "trunk_lean_mean_deg", "trunk_lean_max_deg",
            "trunk_lean_range_deg", "shoulder_swing_range_deg")]

    good_root = Path(args.good_root)
    bad_root = Path(args.bad_root) if args.bad_root else good_root / "bad_run"
    manifest = Path(args.manifest) if args.manifest \
        else good_root / "data" / "recorded" / "validation_manifest.csv"
    out_root = Path(args.out) if args.out else good_root / "work" / "form_model"

    good_all = load_reps(good_root, exclude_incorrect=True)
    if good_all.empty:
        raise SystemExit("No correct-form repetitions found. Run stage 2 first.")

    if args.good_only:
        bad_all = pd.DataFrame()
        print("[note] good-only run: incorrect repetitions are not loaded "
              "and are never scored.")
    elif bad_root.exists():
        bad_all = load_reps(bad_root)
        source_index = build_source_index(bad_root)
        bad_all = attach_manifest(bad_all, manifest, source_index)
    else:
        bad_all = pd.DataFrame()
        print(f"[note] No bad-root at {bad_root}. Fitting only; "
              "nothing to evaluate against.")

    missing = [f for f in FEATURES if f not in good_all.columns]
    if missing:
        raise SystemExit(f"Metrics are missing columns: {missing}. "
                         "Re-run stage 2 with the current version.")

    exercises = sorted(good_all["exercise"].unique()) if args.all_exercises \
        else [args.exercise]

    summary = {}
    for ex in exercises:
        res = run_exercise(ex, good_all, bad_all, args, out_root)
        if res:
            summary[ex] = res

    if summary:
        rows = []
        for ex, res in summary.items():
            for r in res:
                rows.append({"exercise": ex, **r})
        pd.DataFrame(rows).to_csv(out_root / "summary.csv", index=False)
        (out_root / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"\nAll results under {out_root}")
    else:
        print("\nNothing ran. Lower --min-reps or check the exercise name.")


if __name__ == "__main__":
    main()
