"""
bench_pose_accuracy.py
Track A of the pose model comparison: accuracy against real ground truth,
plus inference speed.

Why COCO and not your gym videos
--------------------------------
Accuracy needs ground truth. The gym dataset labels exercise type only, so it
has no keypoint annotations and cannot measure whether a keypoint is correct.
COCO val2017 has 5000 annotated person images and is the benchmark every pose
paper reports on, so your numbers land in the same units as the literature you
cite. Ultralytics downloads it for you on first run, about 1 GB.

Track B (agreement and stability on your own videos) is bench_pose_agreement.py.
Report both. Neither alone answers your supervisor's question.

Output   : work/pose_bench/accuracy/<model>.json  (+ .done marker)
           work/pose_bench/accuracy_table.csv, accuracy_table.md
Resumable: yes, per model.

Usage
-----
python bench_pose_accuracy.py --models yolo11n-pose yolo11s-pose yolo11m-pose
python bench_pose_accuracy.py --skip-val          # speed only, no COCO download
python bench_pose_accuracy.py --report            # rebuild tables from disk
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

import thesis_common as tc

# Verify this list against the current Ultralytics docs before you rely on it.
# Not every YOLO number has official pose weights: many intermediate versions
# are detection only, from different research groups. These are the families
# that ship COCO-Pose weights and are drop-in swappable in Ultralytics.
DEFAULT_MODELS = [
    "yolov8n-pose", "yolov8s-pose", "yolov8m-pose",
    "yolo11n-pose", "yolo11s-pose", "yolo11m-pose", "yolo11l-pose",
]


def bench_dir() -> Path:
    return tc.work() / "pose_bench" / "accuracy"


def out_path_for(model: str) -> Path:
    return bench_dir() / f"{model}.json"


def measure_speed(model, imgsz: int, n_warmup: int, n_iter: int, half: bool) -> Dict:
    """Latency per frame at batch 1, which is what real time deployment means."""
    import torch

    img = np.random.randint(0, 255, (imgsz, imgsz, 3), dtype=np.uint8)

    for _ in range(n_warmup):
        model.predict(img, imgsz=imgsz, verbose=False, half=half, device=0)
    torch.cuda.synchronize()

    times = []
    for _ in range(n_iter):
        t0 = time.perf_counter()
        model.predict(img, imgsz=imgsz, verbose=False, half=half, device=0)
        torch.cuda.synchronize()
        times.append((time.perf_counter() - t0) * 1000.0)

    t = np.array(times)
    return {
        "imgsz": imgsz,
        "precision": "fp16" if half else "fp32",
        "latency_mean_ms": round(float(t.mean()), 2),
        "latency_p95_ms": round(float(np.percentile(t, 95)), 2),
        "fps": round(1000.0 / float(t.mean()), 1),
    }


def model_size_info(model) -> Dict:
    n_params = sum(p.numel() for p in model.model.parameters())
    return {
        "params_millions": round(n_params / 1e6, 2),
        "layers": len(list(model.model.modules())),
    }


def bench_one(model_name: str, imgsz: int, skip_val: bool,
              n_warmup: int, n_iter: int) -> Dict:
    from ultralytics import YOLO

    weights = f"{model_name}.pt"
    model = YOLO(weights)  # downloads from the Ultralytics release on first use

    record: Dict = {"model": model_name, "weights": weights}
    record.update(model_size_info(model))

    record["speed_fp16"] = measure_speed(model, imgsz, n_warmup, n_iter, half=True)
    record["speed_fp32"] = measure_speed(model, imgsz, n_warmup, n_iter, half=False)

    if not skip_val:
        # Downloads COCO val2017 person images and annotations on first run.
        res = model.val(data="coco-pose.yaml", imgsz=imgsz, half=True,
                        device=0, verbose=False, plots=False)
        pose = getattr(res, "pose", None)
        box = getattr(res, "box", None)
        record["coco"] = {
            "pose_mAP50_95": round(float(pose.map), 4) if pose else None,
            "pose_mAP50": round(float(pose.map50), 4) if pose else None,
            "box_mAP50_95": round(float(box.map), 4) if box else None,
            "box_mAP50": round(float(box.map50), 4) if box else None,
        }
    else:
        record["coco"] = None

    return record


def build_report() -> None:
    rows = []
    for p in sorted(bench_dir().glob("*.json")):
        if not tc.is_done(p):
            continue
        r = json.loads(p.read_text())
        coco = r.get("coco") or {}
        rows.append({
            "model": r["model"],
            "params_M": r.get("params_millions"),
            "pose_mAP50_95": coco.get("pose_mAP50_95"),
            "pose_mAP50": coco.get("pose_mAP50"),
            "fp16_ms": r["speed_fp16"]["latency_mean_ms"],
            "fp16_fps": r["speed_fp16"]["fps"],
            "fp32_ms": r["speed_fp32"]["latency_mean_ms"],
            "fp32_fps": r["speed_fp32"]["fps"],
        })
    if not rows:
        print("Nothing benchmarked yet.")
        return

    df = pd.DataFrame(rows).sort_values("params_M")
    out_csv = tc.work() / "pose_bench" / "accuracy_table.csv"
    df.to_csv(out_csv, index=False)

    lines = ["# Pose model comparison: accuracy and speed", "",
             "Accuracy measured on COCO val2017 keypoints, the standard pose "
             "benchmark, because the gym dataset carries no keypoint ground "
             "truth. Latency measured at batch size 1, which is the condition "
             "that matters for real time use.", "",
             "| Model | Params (M) | Pose mAP50-95 | Pose mAP50 | fp16 ms | "
             "fp16 FPS | fp32 ms | fp32 FPS |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in df.iterrows():
        lines.append(
            f"| {r['model']} | {r['params_M']} | {r['pose_mAP50_95']} | "
            f"{r['pose_mAP50']} | {r['fp16_ms']} | {r['fp16_fps']} | "
            f"{r['fp32_ms']} | {r['fp32_fps']} |")
    lines += ["", "Read the table as a trade-off curve, not a ranking. The "
                  "question for this project is whether the extra accuracy of a "
                  "larger model survives into the biomechanical layer. "
                  "bench_downstream.py answers that."]
    (tc.work() / "pose_bench" / "accuracy_table.md").write_text("\n".join(lines))

    print(df.to_string(index=False))
    print(f"\nWritten to {out_csv} and accuracy_table.md")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=DEFAULT_MODELS)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--iters", type=int, default=100)
    ap.add_argument("--skip-val", action="store_true",
                    help="speed only, skips the COCO download and evaluation")
    ap.add_argument("--report", action="store_true", help="rebuild tables only")
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()

    tc.ensure_dirs()
    bench_dir().mkdir(parents=True, exist_ok=True)

    if args.report:
        build_report()
        return

    pending = [m for m in args.models
               if args.redo or not tc.is_done(out_path_for(m))]
    print(f"{len(args.models)} models, {len(pending)} pending.")

    for i, model_name in enumerate(pending, 1):
        out_p = out_path_for(model_name)
        if args.redo:
            tc.clear_done(out_p)
        print(f"\n[{i}/{len(pending)}] {model_name}")
        try:
            with tc.heartbeat("bench_pose_accuracy", model_name):
                rec = bench_one(model_name, args.imgsz, args.skip_val,
                                args.warmup, args.iters)
                tmp = out_p.with_suffix(".json.partial")
                tmp.write_text(json.dumps(rec, indent=2))
                tmp.replace(out_p)
                tc.mark_done(out_p, {"model": model_name})
            sp = rec["speed_fp16"]
            coco = rec.get("coco") or {}
            print(f"    params {rec['params_millions']}M  "
                  f"fp16 {sp['latency_mean_ms']} ms ({sp['fps']} fps)  "
                  f"mAP50-95 {coco.get('pose_mAP50_95')}")
        except KeyboardInterrupt:
            print("\nInterrupted. Completed models are saved.")
            break
        except Exception as e:
            print(f"    [FAIL] {type(e).__name__}: {e}")
            continue

    print()
    build_report()


if __name__ == "__main__":
    main()