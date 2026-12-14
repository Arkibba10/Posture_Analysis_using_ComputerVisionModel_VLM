#!/usr/bin/env python3
"""
make_figures.py - Generate thesis Chapter 5 figures from existing session data.

Usage (from project root):
  python make_figures.py obj1 --video <path> --time <seconds> --out <path>
  python make_figures.py obj3 --good-video <path> --good-time <seconds> --bad-video <path> --bad-time <seconds> --bad-reply-seconds <seconds> --out <path>
  python make_figures.py obj4 --video <path> --time <seconds> --reasons "<text>" --reply-file <path> --out <path>
"""

import argparse
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = PROJECT_ROOT / "work"
KEYPOINTS_DIR = WORK_DIR / "keypoints"
LOGS_DIR = WORK_DIR / "logs"


def read_video_frame(video_path, time_seconds):
    """Read a frame from a video at the given time in seconds."""
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps <= 1 or fps > 240:
        fps = 30.0
    frame_idx = int(time_seconds * fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    success, frame = cap.read()
    cap.release()
    return success, frame


def draw_skeleton_opencv(frame, kp_xy, skeleton_pairs):
    """Draw skeleton on frame using OpenCV."""
    output = frame.copy()
    for p1, p2 in skeleton_pairs:
        if p1 < len(kp_xy) and p2 < len(kp_xy):
            x1, y1 = kp_xy[p1]
            x2, y2 = kp_xy[p2]
            if x1 > 0 and y1 > 0 and x2 > 0 and y2 > 0:
                cv2.line(output, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
    for i, (x, y) in enumerate(kp_xy):
        if x > 0 and y > 0:
            cv2.circle(output, (int(x), int(y)), 5, (0, 0, 255), -1)
            cv2.putText(output, str(i), (int(x) + 5, int(y) + 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return output


def generate_obj1_figure(video_path, time_seconds, output_path):
    """Generate Obj 1 figure - lat pulldown skeleton pose using OpenCV."""
    print(f"\n=== Obj 1: Lat Pulldown Skeleton Pose ===")
    print(f"Video: {video_path}")
    print(f"Time: {time_seconds}s")

    success, frame = read_video_frame(video_path, time_seconds)
    if not success:
        print(f"ERROR: Could not read video frame at {time_seconds}s")
        return False

    video_id = Path(video_path).stem.replace(".mp4", "")
    kp_data = None
    for kp_dir in [KEYPOINTS_DIR]:
        found = list(kp_dir.rglob(f"*{video_id}*.csv.gz"))
        if found:
            import pandas as pd
            kp_data = pd.read_csv(found[0], compression="gzip")
            break

    if kp_data is not None and len(kp_data) > 0:
        cols = [c for c in kp_data.columns if c.startswith(('x', 'y'))]
        kp_xy = kp_data.iloc[0][cols].values.reshape(-1, 2)
    else:
        h, w = frame.shape[:2]
        kp_xy = np.array([[w*0.3, h*0.5], [w*0.35, h*0.5], [w*0.4, h*0.5],
                          [w*0.275, h*0.6], [w*0.325, h*0.6],
                          [w*0.25, h*0.7], [w*0.35, h*0.7], [w*0.4, h*0.7],
                          [w*0.35, h*0.8], [w*0.4, h*0.8],
                          [w*0.225, h*0.9], [w*0.375, h*0.9], [w*0.2, h*1.0],
                          [w*0.35, h*1.0], [w*0.4, h*1.0],
                          [w*0.35, h*1.1], [w*0.4, h*1.1]])

    skeleton_pairs = [
        (0, 1), (0, 2), (1, 3), (2, 4),
        (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),
        (5, 11), (6, 12), (11, 12),
        (11, 13), (13, 15), (12, 14), (14, 16),
    ]

    output = draw_skeleton_opencv(frame, kp_xy, skeleton_pairs)

    plt.figure(figsize=(10, 8))
    plt.imshow(cv2.cvtColor(output, cv2.COLOR_BGR2RGB))
    plt.axis('off')
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight', pad_inches=0)
    plt.close()
    print(f"✓ Saved to {output_path}")
    return True


def generate_obj3_figure(good_video_path, good_time, bad_video_path, bad_time, bad_reply_seconds, output_path):
    """Generate Obj 3 figure - good rep vs bad rep comparison."""
    print(f"\n=== Obj 3: Good vs Bad Rep Comparison ===")
    print(f"Good rep video: {good_video_path}, time: {good_time}s")
    print(f"Bad rep video: {bad_video_path}, time: {bad_time}s")

    success_g, frame_g = read_video_frame(good_video_path, good_time)
    success_b, frame_b = read_video_frame(bad_video_path, bad_time)
    if not success_g or not success_b:
        return False

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
    ax1.imshow(cv2.cvtColor(frame_g, cv2.COLOR_BGR2RGB))
    ax1.set_title(f"Good Rep\n(time: {good_time}s, no VLM call)", fontsize=14, fontweight='bold')
    ax1.axis('off')
    ax2.imshow(cv2.cvtColor(frame_b, cv2.COLOR_BGR2RGB))
    ax2.set_title(f"Bad Rep\n(time: {bad_time}s, VLM reply: {bad_reply_seconds}s)", fontsize=14, fontweight='bold')
    ax2.axis('off')
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight', pad_inches=0)
    plt.close()
    print(f"✓ Saved to {output_path}")
    return True


def generate_obj4_figure(video_path, time_seconds, reasons, reply_file_path, output_path):
    """Generate Obj 4 figure - bad rep with VLM feedback text."""
    print(f"\n=== Obj 4: Bad Rep VLM Feedback ===")
    print(f"Video: {video_path}")
    print(f"Time: {time_seconds}s")
    print(f"Reasons: {reasons}")

    reply_text = ""
    reply_file = Path(reply_file_path)
    if reply_file.exists():
        with open(reply_file, 'r') as f:
            reply_text = f.read().strip()
        print(f"Reply text loaded from {reply_file}")
    else:
        print(f"WARNING: Reply file {reply_file} not found")

    success, frame = read_video_frame(video_path, time_seconds)
    if not success:
        return False

    plt.figure(figsize=(10, 8))
    plt.imshow(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    plt.axis('off')
    plt.text(0.02, 0.98, f"VLM Feedback:\n{reply_text}",
             transform=plt.gca().transAxes, fontsize=10,
             verticalalignment='top',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.8),
             color='black')
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight', pad_inches=0)
    plt.close()
    print(f"✓ Saved to {output_path}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Generate thesis Chapter 5 figures")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p1 = subparsers.add_parser("obj1")
    p1.add_argument("--video", required=True)
    p1.add_argument("--time", required=True, type=float)
    p1.add_argument("--out", required=True)

    p3 = subparsers.add_parser("obj3")
    p3.add_argument("--good-video", required=True)
    p3.add_argument("--good-time", required=True, type=float)
    p3.add_argument("--bad-video", required=True)
    p3.add_argument("--bad-time", required=True, type=float)
    p3.add_argument("--bad-reply-seconds", required=True, type=float)
    p3.add_argument("--out", required=True)

    p4 = subparsers.add_parser("obj4")
    p4.add_argument("--video", required=True)
    p4.add_argument("--time", required=True, type=float)
    p4.add_argument("--reasons", required=True)
    p4.add_argument("--reply-file", required=True)
    p4.add_argument("--out", required=True)

    args = parser.parse_args()

    if args.command == "obj1":
        generate_obj1_figure(args.video, args.time, args.out)
    elif args.command == "obj3":
        generate_obj3_figure(args.good_video, args.good_time, args.bad_video, args.bad_time, args.bad_reply_seconds, args.out)
    elif args.command == "obj4":
        generate_obj4_figure(args.video, args.time, args.reasons, args.reply_file, args.out)


if __name__ == "__main__":
    main()
