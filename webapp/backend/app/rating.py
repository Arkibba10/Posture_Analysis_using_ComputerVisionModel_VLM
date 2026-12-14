"""Blind rating package and expert-answer storage.

The package on disk is read-only. Everything this module needs is public to the
rater: the clip, the strip and the feedback text. Group labels, scores, source
set names and the rating key are never returned by the API.

One integrity rule is enforced: a good-heldout item must not resolve to a file
inside the ``incorrect`` folder. This is the R12 failure mode. The item is
removed from the queue and reported as excluded, never shown with a warning that
invites a verdict anyway.
"""

from __future__ import annotations

import csv
import io
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

from . import config
from .models import (
    ExcludedItemOut,
    ReviewAnswerIn,
    ReviewItemOut,
    ReviewOverviewOut,
)
from .store import read_json, write_json

_LOCK = threading.RLock()


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _plan() -> dict[str, dict[str, str]]:
    return {
        (row.get("item_id") or "").strip(): row
        for row in _read_csv(config.RATING_DIR / "sample_plan.csv")
        if (row.get("item_id") or "").strip()
    }


def _items() -> list[dict[str, str]]:
    return [
        row
        for row in _read_csv(config.RATING_DIR / "rating_items.csv")
        if (row.get("item_id") or "").strip()
    ]


def item_duration_ms(plan_row: dict[str, str] | None) -> int | None:
    if not plan_row:
        return None
    try:
        start = float(plan_row.get("start_frame") or 0)
        end = float(plan_row.get("end_frame") or 0)
        fps = float(plan_row.get("fps") or 0)
    except ValueError:
        return None
    if fps <= 0 or end <= start:
        return None
    return int(round((end - start) / fps * 1000))


def _integrity_reasons(item: dict[str, str], plan_row: dict[str, str] | None) -> list[str]:
    reasons: list[str] = []
    clip = config.RATING_DIR / (item.get("clip") or "")
    if not item.get("clip") or not clip.is_file() or clip.stat().st_size == 0:
        reasons.append("clip file is missing or empty")

    if plan_row is None:
        reasons.append("item has no row in sample_plan.csv")
        return reasons

    source = str(plan_row.get("video_path") or "").strip()
    set_name = str(plan_row.get("set") or "").strip().lower()
    if not source:
        reasons.append("scored source path is empty")
    else:
        path = Path(source)
        parts = [part.lower() for part in path.parts]
        if set_name.startswith("good") and "incorrect" in parts:
            reasons.append(
                "good-heldout item resolves inside the incorrect folder; "
                "the clip is not the scored source"
            )
        if set_name.startswith("bad") and "incorrect" not in parts:
            reasons.append("fault item resolves outside the incorrect folder")
        if config.REQUIRE_SOURCE_FILES and not path.exists():
            reasons.append("scored source file is not present on this machine")

        video_id = str(plan_row.get("video_id") or "").strip()
        tail = video_id.split("__")[-1] if video_id else ""
        if tail and path.stem and _slug(tail) != _slug(path.stem):
            reasons.append("file name does not match the scored video id")

    return reasons


def compute_integrity() -> dict:
    plan = _plan()
    rows = []
    for item in _items():
        item_id = item["item_id"]
        plan_row = plan.get(item_id)
        reasons = _integrity_reasons(item, plan_row)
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
        "rating_dir": str(config.RATING_DIR),
        "items": rows,
        "failed": [row["item_id"] for row in rows if row["verdict"] == "fail"],
    }


def load_package() -> tuple[list[ReviewItemOut], list[ExcludedItemOut], datetime]:
    plan = _plan()
    items: list[ReviewItemOut] = []
    excluded: list[ExcludedItemOut] = []

    for item in _items():
        item_id = item["item_id"]
        reasons = _integrity_reasons(item, plan.get(item_id))
        if reasons:
            excluded.append(ExcludedItemOut(id=item_id, reasons=reasons))
            continue

        exercise = str(item.get("exercise") or "").strip()
        items.append(
            ReviewItemOut(
                id=item_id,
                exercise=exercise,
                title=config.public_title(exercise),
                feedbackText=str(item.get("feedback_text") or "").strip(),
                clipUrl=f"/api/review/items/{item_id}/clip",
                pictureUrl=f"/api/review/items/{item_id}/picture",
                durationMs=item_duration_ms(plan.get(item_id)),
            )
        )

    checked = _integrity_checked_at()
    return items, excluded, checked


def _integrity_checked_at() -> datetime:
    payload = read_json(config.INTEGRITY_JSON)
    if payload:
        try:
            return datetime.fromisoformat(str(payload["generated_at"]))
        except (KeyError, ValueError):
            pass
    return datetime.now(timezone.utc)


def package_paths() -> dict[str, tuple[Path, str]]:
    """Whitelist of files the review endpoints may serve, keyed by item id.

    Only items that pass the integrity rule are listed. An excluded item keeps
    its files on disk but cannot be fetched through the API.
    """
    available, _, _ = load_package()
    allowed = {item.id for item in available}
    out: dict[str, tuple[Path, str]] = {}
    for item in _items():
        item_id = item["item_id"]
        if item_id not in allowed:
            continue
        clip = config.RATING_DIR / (item.get("clip") or "")
        picture = config.RATING_DIR / "media" / (item.get("picture") or "")
        if not picture.is_file():
            picture = config.RATING_DIR / (item.get("picture") or "")
        if item.get("clip"):
            out[f"{item_id}:clip"] = (clip, "video/mp4")
        if item.get("picture"):
            out[f"{item_id}:picture"] = (picture, "image/jpeg")
    return out


def _sanitize_cell(value: str) -> str:
    """Keep Excel from evaluating a cell as a formula."""
    if value and value[0] in "=+-@\t\r":
        return "'" + value
    return value


def read_answers() -> list[dict[str, str]]:
    return _read_csv(config.ANSWERS_CSV)


def answers_by_item() -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in read_answers():
        grouped.setdefault(str(row.get("item_id") or ""), []).append(row)
    return grouped


def save_answer(answer: ReviewAnswerIn) -> None:
    items, _, _ = load_package()
    available = {item.id for item in items}
    if answer.itemId not in available:
        raise ValueError("item is not in the available blind queue")

    with _LOCK:
        fieldnames = ["item_id", "rater", "verdict", "comment", "savedAt"]
        rows = read_answers()
        saved_at = datetime.now(timezone.utc).isoformat()
        key = (answer.itemId.lower(), answer.rater.lower())
        replaced = False
        for row in rows:
            if (str(row.get("item_id", "")).lower(), str(row.get("rater", "")).lower()) == key:
                row.update(
                    {
                        "verdict": answer.verdict,
                        "comment": _sanitize_cell(answer.comment),
                        "savedAt": saved_at,
                    }
                )
                replaced = True
                break
        if not replaced:
            rows.append(
                {
                    "item_id": answer.itemId,
                    "rater": _sanitize_cell(answer.rater),
                    "verdict": answer.verdict,
                    "comment": _sanitize_cell(answer.comment),
                    "savedAt": saved_at,
                }
            )

        config.ANSWERS_CSV.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(
            dir=str(config.ANSWERS_CSV.parent), prefix="answers", suffix=".csv.tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                writer.writeheader()
                for row in rows:
                    writer.writerow({key: row.get(key, "") for key in fieldnames})
            os.replace(tmp, config.ANSWERS_CSV)
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass


def export_csv() -> str:
    rows = read_answers()
    buffer = io.StringIO()
    fieldnames = ["item_id", "rater", "verdict", "comment", "savedAt"]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: row.get(key, "") for key in fieldnames})
    return buffer.getvalue()


def overview() -> ReviewOverviewOut:
    items, excluded, checked = load_package()
    grouped = answers_by_item()
    completed = len([item for item in items if item.id in grouped])
    raters = sorted(
        {
            str(row.get("rater") or "").strip()
            for rows in grouped.values()
            for row in rows
            if str(row.get("rater") or "").strip()
        },
        key=str.lower,
    )
    return ReviewOverviewOut(
        total=len(items) + len(excluded),
        available=len(items),
        completed=completed,
        raters=raters,
        excluded=excluded,
        integrityCheckedAt=checked.isoformat(),
        note=(
            "Blind items only. Excluded items are withheld because their clip could not "
            "be tied to the scored source. No group label, score or rating key is served."
        ),
    )


def write_integrity_report() -> dict:
    payload = compute_integrity()
    config.INTEGRITY_JSON.parent.mkdir(parents=True, exist_ok=True)
    write_json(config.INTEGRITY_JSON, payload)
    return payload
