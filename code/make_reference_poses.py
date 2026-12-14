import csv
import gzip
import json
import os
from pathlib import Path

ROOT = Path(r"E:\G12\G12")
WORK = ROOT / "work"
# work/form_model is what the service loads, so it is the canonical run.
# form_model_9_validated is a local backup of the pre-gate-change run.
VALIDATED = WORK / "form_model"
LEGACY_VALIDATED = WORK / "form_model_9_validated"
KEYPOINTS = WORK / "keypoints"
METRICS = WORK / "metrics"
OUT = ROOT / "webapp" / "backend" / "app" / "reference_poses.json"

EXERCISES = [
    "barbell_biceps_curl",
    "bench_press",
    "deadlift",
    "hammer_curl",
    "lat_pulldown",
    "pull_up",
    "push_up",
    "shoulder_press",
    "squat",
]
NAMES = ["nose", "left_eye", "right_eye", "left_ear", "right_ear",
         "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
         "left_wrist", "right_wrist", "left_hip", "right_hip",
         "left_knee", "right_knee", "left_ankle", "right_ankle"]


def read_gz_csv(path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def keypoints_at(exercise, video_id, frame):
    path = KEYPOINTS / exercise / f"{video_id}.csv.gz"
    if not path.exists():
        return None
    for row in read_gz_csv(path):
        if int(float(row["frame"])) == int(frame):
            return row
    return None


def row_xy(row):
    pts = []
    for name in NAMES:
        x = float(row[f"{name}_x"])
        y = float(row[f"{name}_y"])
        c = float(row[f"{name}_c"])
        pts.append((x, y, c))
    return pts


def normalize(pts):
    """Hip-centred, torso-length units. Returns (17, 3) or None."""
    if pts[11][2] < 0.3 or pts[12][2] < 0.3 or pts[5][2] < 0.3 or pts[6][2] < 0.3:
        return None
    hipx = (pts[11][0] + pts[12][0]) / 2.0
    hipy = (pts[11][1] + pts[12][1]) / 2.0
    shx = (pts[5][0] + pts[6][0]) / 2.0
    shy = (pts[5][1] + pts[6][1]) / 2.0
    torso = ((hipx - shx) ** 2 + (hipy - shy) ** 2) ** 0.5
    if torso < 10:
        return None
    out = []
    for x, y, c in pts:
        out.append(((x - hipx) / torso, (y - hipy) / torso, c))
    return out


def median_points(samples):
    points = []
    for k in range(17):
        xs = [s[k][0] for s in samples if s[k][2] >= 0.3]
        ys = [s[k][1] for s in samples if s[k][2] >= 0.3]
        if not xs:
            points.append(None)
        else:
            points.append([round(statistics.median(xs), 4), round(statistics.median(ys), 4)])
    return points


def _distance(a, b):
    total = 0.0
    n = 0
    for k in range(17):
        if a[k][2] < 0.3 or b[k][2] < 0.3:
            continue
        total += ((a[k][0] - b[k][0]) ** 2 + (a[k][1] - b[k][1]) ** 2) ** 0.5
        n += 1
    return total / n if n else float("inf")


def medoid(samples):
    """A real observed pose at the centre of the group.

    Averaging joints across different camera angles can invent a body shape that
    no athlete made. A medoid is an actual validated rep, so the reference that
    is drawn is always a pose the pipeline really observed.
    """
    best = None
    best_cost = float("inf")
    for candidate in samples:
        cost = sum(_distance(candidate, other) for other in samples)
        if cost < best_cost:
            best, best_cost = candidate, cost
    return best


def pose_points(sample):
    return [None if p[2] < 0.3 else [round(p[0], 4), round(p[1], 4)] for p in sample]


def main():
    result = {}
    for exercise in EXERCISES:
        scores_path = VALIDATED / exercise / "rep_scores.csv"
        if not scores_path.exists():
            scores_path = LEGACY_VALIDATED / exercise / exercise / "rep_scores.csv"
        if not scores_path.exists():
            print("[skip]", exercise, "no rep_scores.csv")
            continue
        scores = list(csv.DictReader(scores_path.open(encoding="utf-8")))
        good = {(r["video_id"], str(r["rep_index"])) for r in scores
                if str(r.get("set", "")).startswith("good_")}

        # metrics: (video_id, rep_index) -> (peak_frame, side)
        windows = {}
        for path in (METRICS / exercise).glob("*.csv.gz"):
            for row in read_gz_csv(path):
                key = (row.get("video_id"), str(row.get("rep_index")))
                if key in good:
                    windows[key] = (int(float(row["peak_frame"])), row.get("side") or "")

        by_side = {}
        for (video_id, rep), (peak, side) in windows.items():
            row = keypoints_at(exercise, video_id, peak)
            if row is None:
                continue
            norm = normalize(row_xy(row))
            if norm is None:
                continue
            by_side.setdefault(side, []).append((norm, video_id, rep))

        if not by_side:
            print("[skip]", exercise, "no usable keypoints")
            continue

        entry = {"views": {}}
        for side, samples in by_side.items():
            if len(samples) < 3:
                continue
            norms = [s[0] for s in samples]
            chosen = medoid(norms)
            chosen_meta = next(s for s in samples if s[0] is chosen)
            entry["views"][side or "unknown"] = {
                "points": pose_points(chosen),
                "n": len(samples),
                "from": {"video_id": chosen_meta[1], "rep_index": chosen_meta[2]},
            }
        if "left" in entry["views"]:
            entry["default"] = "left"
        elif entry["views"]:
            entry["default"] = next(iter(entry["views"]))
        else:
            print("[skip]", exercise, "too few usable samples")
            continue
        result[exercise] = entry
        print(exercise, {k: v.get("n") for k, v in entry["views"].items()})

    OUT.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print("wrote", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
