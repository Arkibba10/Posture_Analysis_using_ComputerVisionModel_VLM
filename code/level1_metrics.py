"""
level1_metrics.py
Validate the two pose weights on COCO val2017 and write Level 1 metrics.

Run from work/eval_metrics, where the local `coco-pose` dataset directory
lives. The data yaml is Ultralytics' packaged `coco-pose.yaml`; only the
val2017 images and pose labels are used. No COCO train download is performed.

From the POSE metrics (not box), record precision, recall, mAP@0.5 and
mAP@0.5:0.95, then compute F1 = 2PR/(P+R). The script stops before writing
level1.csv if either mAP@0.5:0.95 differs from the earlier benchmark by more
than 0.005.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import pandas as pd
from ultralytics import YOLO

EXPECTED = {
    "yolo11n-pose.pt": 0.502,
    "yolo26n-pose.pt": 0.568,
}
TOLERANCE = 0.005


def f1(precision: float, recall: float) -> float:
    denom = precision + recall
    return 2 * precision * recall / denom if denom > 0 else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--weights-dir", type=Path,
                    default=Path(r"E:\G12\G12\code"))
    ap.add_argument("--out-dir", type=Path,
                    default=Path(r"E:\G12\G12\work\eval_metrics"))
    ap.add_argument("--yaml", default="coco-pose.yaml")
    ap.add_argument("--imgsz", type=int, default=640)
    args = ap.parse_args()

    rows = []
    for weights_name, expected in EXPECTED.items():
        weights = args.weights_dir / weights_name
        if not weights.exists():
            raise SystemExit(f"STOP: missing pose weights: {weights}")
        model = YOLO(str(weights))
        metrics = model.val(
            data=args.yaml,
            imgsz=args.imgsz,
            half=True,
            device=0,
            verbose=False,
            plots=False,
            project=str(args.out_dir / "runs"),
            name=weights_name.replace(".pt", "_val"),
            exist_ok=True,
        )
        pose = metrics.pose
        precision = float(pose.mp)
        recall = float(pose.mr)
        map50 = float(pose.map50)
        map50_95 = float(pose.map)
        rows.append({
            "model": weights_name.replace(".pt", ""),
            "weights": weights_name,
            "yaml": args.yaml,
            "imgsz": args.imgsz,
            "precision_pose_mp": precision,
            "recall_pose_mr": recall,
            "f1": f1(precision, recall),
            "map50_pose": map50,
            "map50_95_pose": map50_95,
            "expected_map50_95": expected,
            "abs_diff": abs(map50_95 - expected),
        })
        print(f"{weights_name}: pose P={precision:.6f} R={recall:.6f} "
              f"F1={rows[-1]['f1']:.6f} mAP50={map50:.6f} "
              f"mAP50-95={map50_95:.6f} (expected {expected:.3f}, "
              f"diff {rows[-1]['abs_diff']:.6f})")

    failed = [r for r in rows if r["abs_diff"] > TOLERANCE]
    if failed:
        print("STOP: Level 1 mAP@0.5:0.95 check failed")
        for r in rows:
            print(f"  {r['weights']}: mAP@0.5:0.95 = {r['map50_95_pose']:.6f}, "
                  f"expected {r['expected_map50_95']:.3f}, "
                  f"abs diff = {r['abs_diff']:.6f}")
        raise SystemExit(2)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / "level1.csv"
    pd.DataFrame(rows).round(6).to_csv(out, index=False)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
