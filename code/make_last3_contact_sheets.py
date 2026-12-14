"""
make_last3_contact_sheets.py
Create timestamped contact sheets for the 10 weak-three review clips.

This is a read-only review aid. It writes only PNG contact sheets and an index
to --out-dir. It does not modify videos, labels, caches, model artifacts,
evaluation code or the validator.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import tempfile
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(r"E:\G12\G12")
DEFAULT_VIDEO_ROOT = ROOT / "data" / "recorded" / "incorrect"
DEFAULT_OUT_DIR = Path(tempfile.gettempdir()) / "opencode" / "last3_review_frames"
DEFAULT_MANIFEST = ROOT / "data" / "recorded" / "validation_manifest.csv"

TARGETS = [
    ("bench_press", "Bench Press.mp4"),
    ("bench_press", "Bench press 2.mp4"),
    ("bench_press", "BenchPress.mp4"),
    ("hammer_curl", "Hammer Curl 3.mov"),
    ("hammer_curl", "Hammer Curl.mp4"),
    ("hammer_curl", "Hammer curl2_.mp4"),
    ("hammer_curl", "HammerCurl.mp4"),
    ("shoulder_press", "Shoulder press 2.mov"),
    ("shoulder_press", "Shoulder press.mp4"),
    ("shoulder_press", "ShoulderPress.mp4"),
]

CELL_W = 360
CELL_H = 240
COLS = 3
ROWS = 3
FRAMES = COLS * ROWS


def slugify(value: str) -> str:
    """Return a filesystem-safe slug."""
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def find_video(video_root: Path, filename: str) -> Path | None:
    """Find a video filename case-insensitively under a root."""
    wanted = filename.lower()
    for path in video_root.rglob("*"):
        if path.is_file() and path.name.lower() == wanted:
            return path
    return None


def load_manifest(manifest_path: Path) -> dict[tuple[str, str], dict[str, str]]:
    """Load manifest rows keyed by (exercise id, filename)."""
    if not manifest_path.exists():
        return {}

    rows: dict[tuple[str, str], dict[str, str]] = {}
    with manifest_path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            exercise = slugify(row.get("exercise", ""))
            filename = (row.get("filename", "") or "").strip()
            rows[(exercise, filename)] = row
    return rows


def fit_frame(frame: np.ndarray, width: int, height: int) -> np.ndarray:
    """Letterbox a frame into a fixed-size cell."""
    frame_h, frame_w = frame.shape[:2]
    scale = min(width / frame_w, height / frame_h)
    new_w = max(1, int(round(frame_w * scale)))
    new_h = max(1, int(round(frame_h * scale)))
    resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)

    canvas = np.full((height, width, 3), 24, dtype=np.uint8)
    x0 = (width - new_w) // 2
    y0 = (height - new_h) // 2
    canvas[y0 : y0 + new_h, x0 : x0 + new_w] = resized
    return canvas


def make_sheet(video_path: Path, out_path: Path, manifest_row: dict[str, str]) -> dict[str, object]:
    """Write one 3x3 timestamped contact sheet."""
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"Could not open {video_path}")

    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration = frame_count / fps if fps > 0 else 0.0

    header_h = 76
    footer_h = 26
    sheet = np.full(
        (ROWS * CELL_H + header_h + footer_h, COLS * CELL_W, 3),
        18,
        dtype=np.uint8,
    )

    cv2.putText(
        sheet,
        f"{manifest_row.get('exercise', '').strip()} | {video_path.name}",
        (12, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.72,
        (245, 245, 245),
        2,
        cv2.LINE_AA,
    )
    note = manifest_row.get("fault_type", "") or "(no written fault note)"
    code = manifest_row.get("fault_type_code", "") or "(blank code)"
    cv2.putText(
        sheet,
        f"manifest note: {note[:78]}",
        (12, 53),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.50,
        (200, 200, 200),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        sheet,
        f"manifest code: {code} | duration: {duration:.2f}s | fps: {fps:.2f}",
        (12, 71),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        (170, 170, 170),
        1,
        cv2.LINE_AA,
    )

    if duration > 0:
        timestamps = [duration * (i + 1) / (FRAMES + 1) for i in range(FRAMES)]
    else:
        timestamps = [0.0] * FRAMES

    for index, timestamp in enumerate(timestamps):
        capture.set(cv2.CAP_PROP_POS_MSEC, timestamp * 1000.0)
        ok, frame = capture.read()
        if not ok:
            frame = np.full((CELL_H, CELL_W, 3), 40, dtype=np.uint8)
            cv2.putText(
                frame,
                "FRAME UNAVAILABLE",
                (30, CELL_H // 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.60,
                (120, 120, 120),
                1,
                cv2.LINE_AA,
            )
        else:
            frame = fit_frame(frame, CELL_W, CELL_H)

        cv2.rectangle(
            frame,
            (0, 0),
            (150, 28),
            (15, 15, 15),
            -1,
        )
        cv2.putText(
            frame,
            f"{index + 1:02d} @ {timestamp:.2f}s",
            (8, 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (245, 245, 245),
            1,
            cv2.LINE_AA,
        )

        row = index // COLS
        col = index % COLS
        y0 = header_h + row * CELL_H
        x0 = col * CELL_W
        sheet[y0 : y0 + CELL_H, x0 : x0 + CELL_W] = frame

    capture.release()
    cv2.imwrite(str(out_path), sheet)

    return {
        "exercise": manifest_row.get("exercise", "").strip(),
        "filename": video_path.name,
        "manifest_code": code,
        "duration_s": round(duration, 2),
        "sheet": str(out_path),
    }


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--video-root", type=Path, default=DEFAULT_VIDEO_ROOT)
    ap.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest(args.manifest)
    entries: list[dict[str, object]] = []

    for exercise, filename in TARGETS:
        video_path = find_video(args.video_root, filename)
        if video_path is None:
            raise FileNotFoundError(f"Could not find {filename} under {args.video_root}")

        row = manifest.get(
            (exercise, filename),
            {"exercise": exercise.replace("_", " ").title(), "filename": filename},
        )
        out_path = args.out_dir / f"{exercise}__{slugify(Path(filename).stem)}.png"
        entries.append(make_sheet(video_path, out_path, row))

    index_path = args.out_dir / "index.md"
    lines = [
        "# Weak-three review frames",
        "",
        "- Each sheet has nine frames sampled evenly across the clip.",
        "- Timestamps are printed in the top-left corner of each frame.",
        "- These frames are a review aid only; no labels were changed.",
        "",
    ]
    for entry in entries:
        lines.append(
            f"- `{entry['filename']}` — {entry['exercise']} — "
            f"manifest code: {entry['manifest_code']} — "
            f"duration: {entry['duration_s']} s — "
            f"sheet: `{Path(str(entry['sheet'])).name}`"
        )
    lines.append("")
    index_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"Wrote {len(entries)} contact sheets to {args.out_dir}")
    print(f"Wrote {index_path}")


if __name__ == "__main__":
    main()
