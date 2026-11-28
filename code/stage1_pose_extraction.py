"""
stage1_pose_extraction.py
Run YOLOv11-Pose over every selected video and save COCO-17 keypoints.

Output   : work/keypoints/<exercise>/<video_id>.csv.gz  (+ .done marker)
Resumable: yes, per video. Re-run the same command after any interruption.

Usage
-----
python stage1_pose_extraction.py --limit-per-class 5
python stage1_pose_extraction.py --exercises "barbell biceps curl" "squat"
python stage1_pose_extraction.py                       # everything, ~986 videos
python stage1_pose_extraction.py --status              # progress only, no work
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

import thesis_common as tc


def out_path_for(video_id: str, exercise: str) -> Path:
    return tc.keypoints_dir() / exercise / f"{video_id}.csv.gz"


def extract_one(model, video: dict, out_path: Path, imgsz: int, device: str) -> dict:
    """
    One video -> one dataframe of keypoints.

    Single person scope (FR1): if the detector finds several people we keep
    the highest confidence box only. The count of multi person frames is
    recorded so you can report it honestly.
    """
    import cv2

    cap = cv2.VideoCapture(video["path"])
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    cap.release()
    if not fps or fps <= 1 or fps > 240:
        fps = 30.0  # some crawled files carry a broken fps header

    rows = []
    n_frames = 0
    n_detected = 0
    n_multi = 0

    results = model.predict(
        source=video["path"],
        stream=True,
        verbose=False,
        imgsz=imgsz,
        device=device,
        conf=0.25,
    )

    for frame_idx, res in enumerate(results):
        n_frames += 1
        kps = getattr(res, "keypoints", None)
        boxes = getattr(res, "boxes", None)
        if kps is None or kps.data is None or len(kps.data) == 0:
            continue

        data = kps.data.cpu().numpy()  # (n_person, 17, 3)
        if data.shape[0] > 1:
            n_multi += 1
            if boxes is not None and boxes.conf is not None and len(boxes.conf):
                best = int(np.argmax(boxes.conf.cpu().numpy()))
            else:
                # fall back to the largest mean keypoint confidence
                best = int(np.argmax(data[:, :, 2].mean(axis=1)))
        else:
            best = 0

        person = data[best]
        det_conf = (
            float(boxes.conf.cpu().numpy()[best])
            if boxes is not None and boxes.conf is not None and len(boxes.conf) > best
            else float(person[:, 2].mean())
        )
        n_detected += 1

        row = [frame_idx, round(det_conf, 4)]
        for k in range(17):
            row += [
                round(float(person[k, 0]), 2),
                round(float(person[k, 1]), 2),
                round(float(person[k, 2]), 4),
            ]
        rows.append(row)

    df = pd.DataFrame(rows, columns=tc.keypoint_columns())

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".partial")
    df.to_csv(tmp, index=False, compression="gzip")
    tmp.replace(out_path)  # data file is complete only after this line

    return {
        "video_id": video["video_id"],
        "exercise": video["exercise"],
        "partition": video["partition"],
        "source_path": video["path"],
        "fps": fps,
        "width": width,
        "height": height,
        "n_frames": n_frames,
        "n_detected": n_detected,
        "n_multi_person": n_multi,
        "detection_rate": round(n_detected / n_frames, 4) if n_frames else 0.0,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="yolo11s-pose.pt",
                    help="yolo11n-pose.pt is faster, yolo11s-pose.pt is more accurate")
    ap.add_argument("--exercises", nargs="*", default=None)
    ap.add_argument("--limit-per-class", type=int, default=None)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default=None, help="0 for GPU, cpu for CPU")
    ap.add_argument("--max-items", type=int, default=None,
                    help="stop after N videos this run, then just re-run to continue")
    ap.add_argument("--status", action="store_true", help="print progress and exit")
    ap.add_argument("--redo", action="store_true", help="ignore existing markers")
    args = ap.parse_args()

    tc.ensure_dirs()
    videos = tc.select_videos(tc.discover_videos(), args.exercises, args.limit_per_class)
    if not videos:
        print("No videos matched. Run `python thesis_common.py` to inspect the dataset.")
        sys.exit(1)

    pending = [
        v for v in videos
        if args.redo or not tc.is_done(out_path_for(v["video_id"], v["exercise"]))
    ]
    print(f"Selected {len(videos)} videos, {len(videos) - len(pending)} already done, "
          f"{len(pending)} pending.")
    if args.status:
        return
    if not pending:
        print("Stage 1 complete.")
        return

    device = args.device
    if device is None:
        try:
            import torch
            device = "0" if torch.cuda.is_available() else "cpu"
        except Exception:
            device = "cpu"
    print(f"Device: {device}   Model: {args.model}")

    from ultralytics import YOLO
    model = YOLO(args.model)

    todo = pending[: args.max_items] if args.max_items else pending
    t_start = time.time()

    for i, video in enumerate(todo, 1):
        out_path = out_path_for(video["video_id"], video["exercise"])
        if args.redo:
            tc.clear_done(out_path)
        try:
            with tc.heartbeat("stage1", video["video_id"]):
                meta = extract_one(model, video, out_path, args.imgsz, device)
                tc.mark_done(out_path, meta)
        except KeyboardInterrupt:
            print("\nInterrupted. Progress up to the last completed video is saved.")
            break
        except Exception as e:  # keep going, one bad file must not kill the run
            print(f"  [FAIL] {video['video_id']}: {type(e).__name__}: {e}")
            continue

        elapsed = time.time() - t_start
        rate = elapsed / i
        left = (len(todo) - i) * rate
        print(f"[{i}/{len(todo)}] {video['video_id']}  "
              f"det={tc.read_marker(out_path).get('detection_rate')}  "
              f"eta={left / 60:.1f} min")

    done = sum(1 for v in videos if tc.is_done(out_path_for(v["video_id"], v["exercise"])))
    print(f"\nStage 1: {done}/{len(videos)} videos complete.")
    print(f"Keypoints in {tc.keypoints_dir()}")


if __name__ == "__main__":
    main()