"""
audit_last3.py
Read-only audit of the three weak exercises: bench press, hammer curl and
shoulder press.

The script writes only:
    work/eval_metrics/last3_audit.md

It never writes to work/form_model, raw data, caches, model weights,
thresholds, evaluation code or the validator.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(r"E:\G12\G12")
DEFAULT_FORM_MODEL = ROOT / "work" / "form_model"
DEFAULT_MANIFEST = ROOT / "data" / "recorded" / "validation_manifest.csv"
DEFAULT_OUT = ROOT / "work" / "eval_metrics" / "last3_audit.md"

EXERCISES = {
    "bench_press": "Bench press",
    "hammer_curl": "Hammer curl",
    "shoulder_press": "Shoulder press",
}

KNOWN_CODES = {
    "not_measurable",
    "partial_rom",
    "trunk_lean",
    "shoulder_swing",
    "incomplete_extension",
    "body_wobble",
}

# rep_scores.csv uses these set names; the manifest uses "not_measurable".
SET_ALIASES = {
    "not_measurable": "bad_control",
    "control": "bad_control",
    "unlabeled": "bad_unlabeled",
    "unlabelled": "bad_unlabeled",
}

READINESS = {
    "bench_press": [
        "- [ ] Human-review all three bench clips; the written notes are not labels yet.",
        "- [ ] Create at least 10 measurable fault reps from at least 3 distinct videos.",
        "- [ ] Keep control reps from at least 3 distinct videos and the same camera/source style as the good pool.",
        "- [ ] Re-run Stage 1 and Stage 2 unchanged into a new metrics root; never overwrite `work/form_model`.",
    ],
    "hammer_curl": [
        "- [ ] Resolve the blank `fault_type_code` for `Hammer Curl 3.mov`.",
        "- [ ] Create at least 10 measurable fault reps from at least 3 distinct videos.",
        "- [ ] Add control reps; the current canonical run has 0 controls for this exercise.",
        "- [ ] Human-review every flagged held-good rep and record whether it is a source/video artifact or a real form issue.",
        "- [ ] Re-run Stage 1 and Stage 2 unchanged into a new metrics root; never overwrite `work/form_model`.",
    ],
    "shoulder_press": [
        "- [ ] Human-review all four flagged control reps and their two source videos.",
        "- [ ] Create fault reps from at least 3 distinct videos; currently all 15 come from one video.",
        "- [ ] Add control reps from at least 3 distinct videos and the same camera/source style as the good pool.",
        "- [ ] Adjudicate `incomplete_extension`: require visibly short lockout/extension, not just trunk lean or peak speed.",
        "- [ ] Re-run Stage 1 and Stage 2 unchanged into a new metrics root; never overwrite `work/form_model`.",
    ],
}


def as_flag(value: object) -> int:
    """Return 1 for flagged rows, 0 otherwise."""
    return int(str(value).strip().lower() in {"true", "1", "yes", "y"})


def clean_text(value: object) -> str:
    """Return a stripped string, with blank values as an empty string."""
    if pd.isna(value):
        return ""
    return str(value).strip()


def manifest_key(value: object) -> str:
    """Normalise manifest exercise names to canonical exercise ids."""
    return clean_text(value).lower().replace(" ", "_").replace("-", "_")


def n_flagged(frame: pd.DataFrame, set_name: str) -> int:
    """Count flagged rows in one set."""
    return int(((frame["set"] == set_name) & (frame["_flag"] == 1)).sum())


def n_rows(frame: pd.DataFrame, set_name: str) -> int:
    """Count rows in one set."""
    return int((frame["set"] == set_name).sum())


def n_videos(frame: pd.DataFrame, set_name: str) -> int:
    """Count distinct video ids in one set."""
    return int(frame.loc[frame["set"] == set_name, "video_id"].nunique())


def top_videos(frame: pd.DataFrame, mask: pd.Series, label: str, limit: int = 3) -> list[str]:
    """Report the most concentrated video ids under a boolean mask."""
    sub = frame.loc[mask]
    if sub.empty:
        return [f"- {label}: none"]

    grouped = (
        sub.groupby("video_id")
        .agg(reps=("rep_index", "count"), flagged=("_flag", "sum"))
        .sort_values(["flagged", "reps"], ascending=False)
    )

    lines = [f"- {label}:"]
    for video_id, row in grouped.head(limit).iterrows():
        lines.append(
            f"  - `{video_id}` — {int(row['reps'])} reps, {int(row['flagged'])} flagged"
        )
    return lines


def manifest_issue_lines(manifest: pd.DataFrame, key: str) -> list[str]:
    """Report label issues for one exercise without exposing performer ids."""
    rows = manifest.loc[manifest["_key"] == key].copy()
    if rows.empty:
        return ["- Manifest: no rows found"]

    lines: list[str] = []

    blank = rows.loc[rows["fault_type_code"] == ""]
    if not blank.empty:
        names = ", ".join(f"`{clean_text(x)}`" for x in blank["filename"])
        lines.append(f"- Blank fault code: {names}")

    not_measurable = rows.loc[
        (rows["fault_type_code"] == "not_measurable") & (rows["fault_type"] != "")
    ]
    if not_measurable.empty:
        lines.append("- not_measurable with written fault note: none")
    else:
        lines.append("- not_measurable with written fault note:")
        for _, row in not_measurable.iterrows():
            lines.append(
                f"  - `{clean_text(row['filename'])}` — {clean_text(row['fault_type'])}"
            )

    unknown = rows.loc[
        (rows["fault_type_code"] != "")
        & (~rows["fault_type_code"].isin(KNOWN_CODES))
    ]
    if not unknown.empty:
        names = ", ".join(f"`{clean_text(x)}`" for x in unknown["filename"])
        lines.append(f"- Unknown fault code: {names}")

    views = Counter(clean_text(x) or "unrecorded" for x in rows["camera_view"])
    view_text = ", ".join(f"{view} {count}" for view, count in sorted(views.items()))
    lines.append(f"- Manifest camera views: {view_text}")

    return lines


def exercise_section(
    key: str, frame: pd.DataFrame, manifest: pd.DataFrame
) -> list[str]:
    """Build the audit section for one weak exercise."""
    display = EXERCISES[key]
    detected = n_flagged(frame, "bad_fault")
    faults = n_rows(frame, "bad_fault")
    held = n_rows(frame, "good_heldout")
    held_flags = n_flagged(frame, "good_heldout")
    controls = n_rows(frame, "bad_control")
    control_flags = n_flagged(frame, "bad_control")
    unlabelled = n_rows(frame, "bad_unlabeled")

    lines = [
        f"## {display}",
        "",
        f"- Canonical source: `work/form_model/{key}/rep_scores.csv`.",
        f"- Good train reps: {n_rows(frame, 'good_train')}.",
        f"- Held-out good reps: {held}.",
        f"- Fault reps: {faults}.",
        f"- Control reps: {controls}.",
        f"- Unlabelled reps: {unlabelled}.",
        f"- Faults detected: {fmt_ratio(detected, faults)}.",
        f"- Held-out good reps flagged: {fmt_ratio(held_flags, held)}.",
        f"- Control reps flagged: {fmt_ratio(control_flags, controls)}.",
        f"- Distinct fault videos: {n_videos(frame, 'bad_fault')}.",
        f"- Distinct control videos: {n_videos(frame, 'bad_control')}.",
        "",
        "### Label issues",
        "",
        *manifest_issue_lines(manifest, key),
        "",
        "### Video concentration",
        "",
        *top_videos(
            frame,
            frame["set"] == "bad_fault",
            "Fault reps by video",
        ),
        "",
        *top_videos(
            frame,
            (frame["set"] == "good_heldout") & (frame["_flag"] == 1),
            "Flagged held-good reps by video",
        ),
        "",
        *top_videos(
            frame,
            (frame["set"] == "bad_control") & (frame["_flag"] == 1),
            "Flagged control reps by video",
        ),
        "",
        "### Strengthening readiness",
        "",
        *READINESS[key],
        "",
    ]
    return lines


def fmt_ratio(numerator: int, denominator: int) -> str:
    """Format a count ratio without converting it to a percentage."""
    if denominator == 0:
        return "undefined"
    return f"{numerator}/{denominator}"


def build_report(form_model_dir: Path, manifest_path: Path) -> str:
    """Build the full read-only audit report."""
    manifest = pd.read_csv(manifest_path, keep_default_na=False)
    manifest["_key"] = manifest["exercise"].map(manifest_key)

    lines = [
        "# Weak-three strengthening audit",
        "",
        "- Scope: bench press, hammer curl and shoulder press.",
        "- This report is read-only with respect to `work/form_model`.",
        "- No weights, thresholds, evaluation code, gate values or validator logic were changed.",
        "- Readiness targets below are data-collection targets, not model thresholds.",
        "- Counts are shown as counts; no rates are inferred for exercises with too few faults.",
        "",
        "## Why these three are weak",
        "",
        "- Bench press: 0 measurable fault reps, so detection is undefined.",
        "- Hammer curl: 1 measurable fault rep, 5 unlabelled reps, 0 controls and 12/36 held-good reps flagged.",
        "- Shoulder press: all 15 fault reps come from one video and all 4 controls are flagged.",
        "",
    ]

    for key in EXERCISES:
        scores_path = form_model_dir / key / "rep_scores.csv"
        if not scores_path.exists():
            lines.extend([f"## {EXERCISES[key]}", "", f"- Missing: `{scores_path}`.", ""])
            continue

        scores = pd.read_csv(scores_path)
        scores["set"] = scores["set"].map(
            lambda value: SET_ALIASES.get(clean_text(value), clean_text(value))
        )
        scores["_flag"] = scores["flagged"].map(as_flag)
        lines.extend(exercise_section(key, scores, manifest))

    lines.extend(
        [
            "## Shared rules for the next pass",
            "",
            "- Keep the canonical Mahalanobis model as the shipped detector until a new evidence package exists.",
            "- Do not switch models or thresholds just to make these exercises look stronger.",
            "- Keep bad repetitions evaluation-only; never fit the one-class model on them.",
            "- Keep video-level train/held-out separation for any newly collected clips.",
            "- Store new labels and scores in new directories; never overwrite `work/form_model`.",
            "- Use the label guide in `work/eval_metrics/last3_label_guide.md` for human adjudication.",
            "",
        ]
    )

    return "\n".join(lines)


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--form-model-dir", type=Path, default=DEFAULT_FORM_MODEL)
    ap.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    report = build_report(args.form_model_dir, args.manifest)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
