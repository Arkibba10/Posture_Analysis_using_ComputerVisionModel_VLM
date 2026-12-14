"""
thesis_common.py
Shared paths, checkpointing, logging and dataset discovery for the
CSE 400-B posture analysis pipeline.

Checkpoint model
----------------
Every stage writes ONE output file per video. A video is only considered
finished when a sidecar marker file `<output>.done` exists. The marker is
written last, after the data file is closed and flushed. So if power dies
mid write, the data file may be partial but the marker will be missing, and
the next run simply redoes that one video. Nothing else is lost.

All derived results live on Google Drive, so a PC change or a dead Colab
session costs you nothing. The raw dataset stays on local Colab disk
because it is large and re-downloadable in a few minutes.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import traceback
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------

DEFAULT_ROOT = "/content/drive/MyDrive/thesis_400b"
DEFAULT_DATA = "/content/data"


def root() -> Path:
    """Drive-backed project root. Override with env var THESIS_ROOT."""
    return Path(os.environ.get("THESIS_ROOT", DEFAULT_ROOT))


def data_root() -> Path:
    """Local dataset root. Override with env var THESIS_DATA."""
    return Path(os.environ.get("THESIS_DATA", DEFAULT_DATA))


def work() -> Path:
    return root() / "work"


def keypoints_dir() -> Path:
    return work() / "keypoints"


def metrics_dir() -> Path:
    return work() / "metrics"


def bands_dir() -> Path:
    return work() / "bands"


def frames_dir() -> Path:
    return work() / "frames"


def vlm_dir() -> Path:
    return work() / "vlm"


def logs_dir() -> Path:
    return work() / "logs"


def ensure_dirs() -> None:
    for d in (
        work(),
        keypoints_dir(),
        metrics_dir(),
        bands_dir(),
        frames_dir(),
        vlm_dir(),
        logs_dir(),
    ):
        d.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------
# Checkpoint primitives
# --------------------------------------------------------------------------


def marker_for(out_path: Path) -> Path:
    return out_path.with_name(out_path.name + ".done")


def is_done(out_path: Path) -> bool:
    """True only if both the data file and its completion marker exist."""
    return out_path.exists() and marker_for(out_path).exists()


def mark_done(out_path: Path, meta: Optional[Dict[str, Any]] = None) -> None:
    """Write the completion marker. Call this LAST, after the data is on disk."""
    payload = dict(meta or {})
    payload["finished_at"] = time.time()
    m = marker_for(out_path)
    m.parent.mkdir(parents=True, exist_ok=True)
    with open(m, "w") as f:
        json.dump(payload, f)
        f.flush()
        os.fsync(f.fileno())


def read_marker(out_path: Path) -> Dict[str, Any]:
    m = marker_for(out_path)
    if not m.exists():
        return {}
    try:
        return json.loads(m.read_text())
    except Exception:
        return {}


def clear_done(out_path: Path) -> None:
    """Force a redo of one item."""
    for p in (marker_for(out_path), out_path):
        if p.exists():
            p.unlink()


# --------------------------------------------------------------------------
# Logging (append only JSONL, safe to lose the last line)
# --------------------------------------------------------------------------


def log_event(stage: str, payload: Dict[str, Any]) -> None:
    logs_dir().mkdir(parents=True, exist_ok=True)
    rec = dict(payload)
    rec["ts"] = time.time()
    rec["stage"] = stage
    line = json.dumps(rec, default=str)
    with open(logs_dir() / f"{stage}.jsonl", "a") as f:
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())


def log_failure(stage: str, video_id: str, err: BaseException) -> None:
    log_event(
        stage,
        {
            "video_id": video_id,
            "status": "failed",
            "error": f"{type(err).__name__}: {err}",
            "traceback": traceback.format_exc(limit=4),
        },
    )


@contextmanager
def heartbeat(stage: str, video_id: str):
    """Log start and end of one item so a crashed run leaves a trace."""
    t0 = time.time()
    log_event(stage, {"video_id": video_id, "status": "start"})
    try:
        yield
    except BaseException as e:  # noqa: BLE001 - we re-raise after logging
        log_failure(stage, video_id, e)
        raise
    else:
        log_event(
            stage,
            {"video_id": video_id, "status": "ok", "seconds": round(time.time() - t0, 2)},
        )


# --------------------------------------------------------------------------
# Dataset discovery
# --------------------------------------------------------------------------

_SLUG_RE = re.compile(r"[^a-z0-9]+")

VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}


def slugify(text: str) -> str:
    return _SLUG_RE.sub("_", text.strip().lower()).strip("_")


# --------------------------------------------------------------------------
# Viewpoint gate
# --------------------------------------------------------------------------
# `frontality` is shoulder width over torso length. Near 1 is a frontal view,
# near 0 a pure side view. The original uniform band 0.30-1.40 deleted side-on
# footage.
#
# Widening it is not free: a single Mahalanobis model has to cover every
# accepted view, so adding pure side views broadens the good distribution and
# pushes the 5% threshold out past real faults. That is what happened to squat
# and deadlift. Push-up is the exception: its old model was data-starved
# (54% held-out false alarms) and the side views cut that to 7% with detection
# unchanged. So the side view is accepted for push-up only; the widest test is
# recorded as an ablation under work/eval_metrics/view_gate_ablation.md.
#
# This is the single source of truth: training, reference bands and the live
# pipeline all read it, so a clip cannot pass one gate and fail another.
FRONTALITY_DEFAULT = (0.30, 1.40)
FRONTALITY_BOUNDS: Dict[str, Tuple[float, float]] = {
    "push_up": (0.0, 1.40),
}
SAGITTAL_EXERCISES = tuple(FRONTALITY_BOUNDS)


def frontality_bounds(exercise: Optional[str],
                      default: Tuple[float, float] = FRONTALITY_DEFAULT,
                      ) -> Tuple[float, float]:
    """Allowed (min, max) frontality for one exercise."""
    return FRONTALITY_BOUNDS.get(str(exercise or ""), default)


def discover_videos(
    base: Optional[Path] = None,
    partitions: Iterable[str] = ("data-btc", "data-crawl"),
) -> List[Dict[str, str]]:
    """
    Walk the dataset and return one record per video.

    Expected layout (Kaggle philosopher0808/gym-workoutexercises-video):
        <base>/**/raw_data/data-btc/<exercise name>/<file>.mp4
        <base>/**/raw_data/data-crawl/<exercise name>/<file>.mp4

    If your extracted folders differ, this still works as long as each video
    sits inside a folder named after its exercise, and somewhere above that
    there is a folder whose name matches one of `partitions`. Run
    `python thesis_common.py` to print what it found before you trust it.
    """
    base = Path(base or data_root())
    found: List[Dict[str, str]] = []
    seen = set()

    for path in base.rglob("*"):
        if path.suffix.lower() not in VIDEO_EXTS or not path.is_file():
            continue
        parts = [p.name for p in path.parents]
        partition = next((p for p in parts if p in set(partitions)), "unknown")
        exercise = path.parent.name
        ex_slug = slugify(exercise)
        vid = f"{slugify(partition)}__{ex_slug}__{slugify(path.stem)}"
        if vid in seen:
            vid = f"{vid}__{abs(hash(str(path))) % 10_000}"
        seen.add(vid)
        found.append(
            {
                "video_id": vid,
                "exercise": ex_slug,
                "exercise_label": exercise,
                "partition": partition,
                "path": str(path),
            }
        )

    # Deterministic order. Resuming or subsampling always picks the same items.
    found.sort(key=lambda r: (r["exercise"], r["partition"], r["video_id"]))
    return found


def select_videos(
    videos: List[Dict[str, str]],
    exercises: Optional[List[str]] = None,
    limit_per_class: Optional[int] = None,
) -> List[Dict[str, str]]:
    """Filter by exercise and take the first N per class (deterministic)."""
    if exercises:
        wanted = {slugify(e) for e in exercises}
        videos = [v for v in videos if v["exercise"] in wanted]
    if limit_per_class:
        out, counts = [], {}
        for v in videos:
            c = counts.get(v["exercise"], 0)
            if c < limit_per_class:
                out.append(v)
                counts[v["exercise"]] = c + 1
        videos = out
    return videos


# --------------------------------------------------------------------------
# COCO-17 layout, used by every later stage
# --------------------------------------------------------------------------

COCO_KEYPOINTS = [
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle",
]
KP = {name: i for i, name in enumerate(COCO_KEYPOINTS)}

COCO_SKELETON = [
    (5, 7), (7, 9), (6, 8), (8, 10), (5, 6),
    (5, 11), (6, 12), (11, 12), (11, 13), (13, 15),
    (12, 14), (14, 16), (0, 5), (0, 6),
]


def keypoint_columns() -> List[str]:
    cols = ["frame", "det_conf"]
    for name in COCO_KEYPOINTS:
        cols += [f"{name}_x", f"{name}_y", f"{name}_c"]
    return cols


# --------------------------------------------------------------------------
# CLI: sanity check the dataset layout
# --------------------------------------------------------------------------

if __name__ == "__main__":
    ensure_dirs()
    vids = discover_videos()
    print(f"Project root : {root()}")
    print(f"Dataset root : {data_root()}")
    print(f"Videos found : {len(vids)}\n")
    by_class: Dict[str, Dict[str, int]] = {}
    for v in vids:
        by_class.setdefault(v["exercise"], {}).setdefault(v["partition"], 0)
        by_class[v["exercise"]][v["partition"]] += 1
    print(f"{'exercise':<28} {'btc':>6} {'crawl':>7} {'total':>7}")
    print("-" * 52)
    t_btc = t_crawl = 0
    for ex in sorted(by_class):
        btc = by_class[ex].get("data-btc", 0)
        crawl = by_class[ex].get("data-crawl", 0)
        t_btc += btc
        t_crawl += crawl
        print(f"{ex:<28} {btc:>6} {crawl:>7} {btc + crawl:>7}")
    print("-" * 52)
    print(f"{'TOTAL':<28} {t_btc:>6} {t_crawl:>7} {t_btc + t_crawl:>7}")
    print("\nThese counts are exactly what belongs in Table 4.1 of the report.")
    if not vids:
        print("\nNothing found. Check THESIS_DATA and that the zip was extracted.", file=sys.stderr)