"""Check that every blind rating clip is tied to its scored source.

Read-only with respect to ``work/rating_round_validated``. Writes only the
report under ``work/eval_metrics``.

The rule that matters: a good-heldout item must not resolve to a file inside a
folder named ``incorrect``. That is the R12 failure: the slug-tail fallback in
``make_rating_items.VideoFinder`` matched a different local video with the same
file stem.

Usage:
    python code/check_rating_package_integrity.py
    python code/check_rating_package_integrity.py --rating-dir work/rating_round_validated
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_RATING = ROOT / "work" / "rating_round_validated"
DEFAULT_OUT = ROOT / "work" / "eval_metrics"


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def check(rating_dir: Path) -> dict:
    plan = {
        row["item_id"]: row
        for row in read_csv(rating_dir / "sample_plan.csv")
        if row.get("item_id")
    }
    items = [row for row in read_csv(rating_dir / "rating_items.csv") if row.get("item_id")]

    rows = []
    for item in items:
        item_id = item["item_id"]
        plan_row = plan.get(item_id)
        reasons: list[str] = []

        clip = rating_dir / (item.get("clip") or "")
        if not item.get("clip") or not clip.is_file() or clip.stat().st_size == 0:
            reasons.append("clip file is missing or empty")

        if plan_row is None:
            reasons.append("item has no row in sample_plan.csv")
        else:
            source_text = (plan_row.get("video_path") or "").strip()
            set_name = (plan_row.get("set") or "").strip().lower()
            if not source_text:
                reasons.append("scored source path is empty")
            else:
                source = Path(source_text)
                parts = [part.lower() for part in source.parts]
                if set_name.startswith("good") and "incorrect" in parts:
                    reasons.append(
                        "good-heldout item resolves inside the incorrect folder; "
                        "the clip is not the scored source"
                    )
                if set_name.startswith("bad") and "incorrect" not in parts:
                    reasons.append("fault item resolves outside the incorrect folder")
                if not source.exists():
                    reasons.append("scored source file is not present on this machine")

                video_id = (plan_row.get("video_id") or "").strip()
                tail = video_id.split("__")[-1] if video_id else ""
                if tail and source.stem and slug(tail) != slug(source.stem):
                    reasons.append("file name does not match the scored video id")

        rows.append(
            {
                "item_id": item_id,
                "exercise": item.get("exercise", ""),
                "set": (plan_row or {}).get("set", ""),
                "clip": item.get("clip", ""),
                "verdict": "fail" if reasons else "pass",
                "reasons": reasons,
            }
        )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "rating_dir": str(rating_dir),
        "items": rows,
        "failed": [row["item_id"] for row in rows if row["verdict"] == "fail"],
    }


def write_report(payload: dict, out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "rating_package_integrity.json"
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "# Rating package integrity",
        "",
        f"Checked: {payload['generated_at']}",
        f"Package: `{payload['rating_dir']}`",
        "",
        "Read-only check. The package and `rating_key.csv` were not modified.",
        "",
        "| Item | Set | Verdict | Reason |",
        "|---|---|---|---|",
    ]
    for row in payload["items"]:
        reason = "; ".join(row["reasons"]) or "—"
        lines.append(
            f"| {row['item_id']} | {row['set']} | {row['verdict']} | {reason} |"
        )
    lines += [
        "",
        f"**Failed:** {', '.join(payload['failed']) if payload['failed'] else 'none'}",
        "",
        "A failed item is withheld from the web reviewer queue. It is not shown with a "
        "warning that invites a verdict anyway. Supply the scored source clip and "
        "regenerate the affected item to bring it back.",
        "",
    ]
    md_path = out_dir / "rating_package_integrity.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rating-dir", type=Path, default=DEFAULT_RATING)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    payload = check(args.rating_dir)
    json_path, md_path = write_report(payload, args.out_dir)
    print(f"checked {len(payload['items'])} items")
    print(f"failed: {', '.join(payload['failed']) if payload['failed'] else 'none'}")
    print(f"wrote {json_path}")
    print(f"wrote {md_path}")


if __name__ == "__main__":
    main()
