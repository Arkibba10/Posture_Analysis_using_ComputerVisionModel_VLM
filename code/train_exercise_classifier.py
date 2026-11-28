"""
train_exercise_classifier.py
Train a temporal model to recognise exercise type from YOLO pose keypoints.

Why this task
-------------
It is the one thing in the project that is trainable today with real labels
and no confound. The dataset's folder names are genuine ground truth for
exercise type, the keypoints are already extracted, and the task sits in the
literature the report already cites (Bi-LSTM and LSTM over pose sequences).
It also fills a gap the project measured itself: single-frame VLM
classification reached 44.7 percent on 22 classes, which is why the
architecture keeps the pose layer authoritative. A trained temporal model is
the proper answer to that, and the comparison is a real result.

What it does NOT do: it does not classify form quality. That needs a
correct-form control recorded under the same conditions as the incorrect set,
because a model trained on dataset-good versus phone-bad learns the camera,
not the posture.

Method
------
Features per frame (60 values):
  34  keypoint x, y, centred on mid-hip and divided by torso length, so body
      size, camera distance and position in frame all cancel out
  17  per-keypoint confidence, so the model can learn to distrust occluded
      joints rather than treating a dropout as a real position
   9  joint angles (both elbows, shoulders, hips, knees, and trunk from
      vertical), divided by 180. These are scale and translation invariant
      and are the same quantities the biomechanical layer uses.

Sequences are cut into fixed-length windows. The split is BY VIDEO, never by
window: two windows from the same clip are nearly identical, so splitting by
window would leak the test set into training and inflate accuracy by a wide
margin. Reported numbers would be meaningless.

Model: 2-layer bidirectional LSTM, mean and max pooled over time, then a
linear classifier. Small enough to train in minutes on a 4090.

Checkpointing
-------------
A checkpoint is written after every epoch (last.pt) plus the best model so
far by validation macro F1 (best.pt), and the full history as JSON. Re-run
the same command after any interruption and it resumes from the last epoch.
The feature cache is built once and reused.

Usage
-----
python train_exercise_classifier.py --prep-only
python train_exercise_classifier.py --epochs 40
python train_exercise_classifier.py --epochs 40 --run-name bilstm_v2
python train_exercise_classifier.py --evaluate-only --run-name bilstm_v2
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

import thesis_common as tc

# --------------------------------------------------------------------------
# Feature construction
# --------------------------------------------------------------------------

MIN_KP_CONF = 0.5
N_FEATURES = 34 + 17 + 9

ANGLE_TRIPLES = [
    ("left_shoulder", "left_elbow", "left_wrist"),
    ("right_shoulder", "right_elbow", "right_wrist"),
    ("left_hip", "left_shoulder", "left_elbow"),
    ("right_hip", "right_shoulder", "right_elbow"),
    ("left_shoulder", "left_hip", "left_knee"),
    ("right_shoulder", "right_hip", "right_knee"),
    ("left_hip", "left_knee", "left_ankle"),
    ("right_hip", "right_knee", "right_ankle"),
]


def _angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    v1, v2 = a - b, c - b
    n1 = np.linalg.norm(v1, axis=-1)
    n2 = np.linalg.norm(v2, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        cos = np.sum(v1 * v2, axis=-1) / (n1 * n2)
    out = np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))
    out[(n1 == 0) | (n2 == 0) | ~np.isfinite(out)] = np.nan
    return out


def _vertical(frm: np.ndarray, to: np.ndarray) -> np.ndarray:
    v = to - frm
    n = np.linalg.norm(v, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        cos = (-v[..., 1]) / n
    out = np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))
    out[(n == 0) | ~np.isfinite(out)] = np.nan
    return out


def features_from_keypoints(df: pd.DataFrame) -> np.ndarray:
    """(n_frames, 60) float32 feature matrix for one video."""
    n = len(df)
    xy = np.zeros((n, 17, 2), dtype=np.float64)
    conf = np.zeros((n, 17), dtype=np.float64)
    for i, name in enumerate(tc.COCO_KEYPOINTS):
        xy[:, i, 0] = df[f"{name}_x"].to_numpy(float)
        xy[:, i, 1] = df[f"{name}_y"].to_numpy(float)
        conf[:, i] = df[f"{name}_c"].to_numpy(float)

    masked = xy.copy()
    masked[conf < MIN_KP_CONF] = np.nan

    kp = {name: masked[:, i, :] for i, name in enumerate(tc.COCO_KEYPOINTS)}
    mid_sh = (kp["left_shoulder"] + kp["right_shoulder"]) / 2.0
    mid_hip = (kp["left_hip"] + kp["right_hip"]) / 2.0

    # Scale reference. Torso length first; shoulder width is the fallback for
    # frames where a hip is missing, and a frame with neither is dropped to
    # zeros and flagged by its confidence channel.
    torso = np.linalg.norm(mid_sh - mid_hip, axis=-1)
    sh_w = np.linalg.norm(kp["left_shoulder"] - kp["right_shoulder"], axis=-1)
    scale = np.where(np.isfinite(torso) & (torso > 1e-6), torso, sh_w)
    scale = np.where(np.isfinite(scale) & (scale > 1e-6), scale, np.nan)

    origin = np.where(np.isfinite(mid_hip), mid_hip, mid_sh)

    with np.errstate(invalid="ignore", divide="ignore"):
        norm = (masked - origin[:, None, :]) / scale[:, None, None]
    norm = np.nan_to_num(norm, nan=0.0, posinf=0.0, neginf=0.0)
    norm = np.clip(norm, -6.0, 6.0)  # a few outliers survive bad tracking

    angles = np.full((n, 9), np.nan)
    for j, (a, b, c) in enumerate(ANGLE_TRIPLES):
        angles[:, j] = _angle(kp[a], kp[b], kp[c])
    angles[:, 8] = _vertical(mid_hip, mid_sh)
    angles = np.nan_to_num(angles / 180.0, nan=0.0)

    feat = np.concatenate(
        [norm.reshape(n, 34), conf.astype(np.float64), angles], axis=1
    )
    return feat.astype(np.float32)


# --------------------------------------------------------------------------
# Cache building
# --------------------------------------------------------------------------


def cache_path() -> Path:
    return tc.work() / "training" / "features.npz"


def build_cache(min_videos_per_class: int, min_frames: int) -> dict:
    """Walk every finished keypoint file and store one feature matrix per video."""
    kp_root = tc.keypoints_dir()
    files = sorted(kp_root.rglob("*.csv.gz"))
    if not files:
        raise SystemExit(f"No keypoints under {kp_root}. Run stage 1 first.")

    per_class: Dict[str, List[Tuple[str, np.ndarray]]] = {}
    skipped = 0
    for i, f in enumerate(files, 1):
        if not tc.is_done(f):
            continue
        exercise = f.parent.name
        video_id = f.name[: -len(".csv.gz")]
        try:
            df = pd.read_csv(f)
        except Exception:
            skipped += 1
            continue
        if len(df) < min_frames:
            skipped += 1
            continue
        feat = features_from_keypoints(df)
        per_class.setdefault(exercise, []).append((video_id, feat))
        if i % 100 == 0:
            print(f"  read {i}/{len(files)} files")

    kept = {k: v for k, v in per_class.items() if len(v) >= min_videos_per_class}
    dropped = {k: len(v) for k, v in per_class.items() if k not in kept}
    if dropped:
        print(f"\nClasses dropped for having under {min_videos_per_class} videos:")
        for k, v in sorted(dropped.items()):
            print(f"  {k}: {v}")
    if len(kept) < 2:
        raise SystemExit(
            f"Only {len(kept)} class(es) have at least {min_videos_per_class} "
            "videos. Extract more of the dataset with stage 1 before training."
        )

    classes = sorted(kept)
    arrays, video_ids, labels, lengths = [], [], [], []
    for ci, cls in enumerate(classes):
        for vid, feat in kept[cls]:
            arrays.append(feat)
            video_ids.append(vid)
            labels.append(ci)
            lengths.append(len(feat))

    flat = np.concatenate(arrays, axis=0)
    offsets = np.cumsum([0] + lengths)

    out = cache_path()
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out,
        flat=flat,
        offsets=offsets.astype(np.int64),
        labels=np.array(labels, dtype=np.int64),
        video_ids=np.array(video_ids),
        classes=np.array(classes),
    )
    print(f"\nCache written to {out}")
    print(f"  {len(classes)} classes, {len(video_ids)} videos, "
          f"{flat.shape[0]} frames, {skipped} files skipped")
    for ci, cls in enumerate(classes):
        print(f"    {cls:<26} {int((np.array(labels) == ci).sum()):>4} videos")
    return {"classes": classes, "n_videos": len(video_ids)}


def load_cache() -> dict:
    p = cache_path()
    if not p.exists():
        raise SystemExit("No feature cache. Run with --prep-only first.")
    z = np.load(p, allow_pickle=False)
    return {
        "flat": z["flat"],
        "offsets": z["offsets"],
        "labels": z["labels"],
        "video_ids": [str(v) for v in z["video_ids"]],
        "classes": [str(c) for c in z["classes"]],
    }


# --------------------------------------------------------------------------
# Windowing and splitting
# --------------------------------------------------------------------------


def make_windows(cache: dict, idx: np.ndarray, win: int,
                 stride: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cut the selected videos into fixed-length windows."""
    flat, offsets, labels = cache["flat"], cache["offsets"], cache["labels"]
    xs, ys, vs = [], [], []
    for v in idx:
        s, e = int(offsets[v]), int(offsets[v + 1])
        seq = flat[s:e]
        if len(seq) < win:
            pad = np.zeros((win - len(seq), seq.shape[1]), dtype=seq.dtype)
            seq = np.concatenate([seq, pad], axis=0)
        starts = list(range(0, len(seq) - win + 1, stride))
        if not starts:
            starts = [0]
        for st in starts:
            xs.append(seq[st: st + win])
            ys.append(labels[v])
            vs.append(v)
    if not xs:
        raise SystemExit(
            "A data split came out empty. Lower --min-videos-per-class, or "
            "extract more videos with stage 1 before training."
        )
    return (np.stack(xs).astype(np.float32),
            np.array(ys, dtype=np.int64),
            np.array(vs, dtype=np.int64))


def split_by_video(labels: np.ndarray, seed: int,
                   val_frac: float, test_frac: float
                   ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Stratified split at the VIDEO level.

    Windows from one clip are nearly identical, so a window-level split would
    put near-duplicates on both sides and inflate accuracy. Every reported
    number here is on videos the model has never seen.
    """
    rng = np.random.default_rng(seed)
    train, val, test = [], [], []
    for c in np.unique(labels):
        idx = np.where(labels == c)[0]
        rng.shuffle(idx)
        n = len(idx)
        n_test = max(1, int(round(n * test_frac)))
        n_val = max(1, int(round(n * val_frac)))
        if n - n_test - n_val < 1:          # tiny class, keep one for training
            n_test = min(n_test, max(0, n - 2))
            n_val = min(n_val, max(0, n - 1 - n_test))
        test += idx[:n_test].tolist()
        val += idx[n_test:n_test + n_val].tolist()
        train += idx[n_test + n_val:].tolist()
    return np.array(train), np.array(val), np.array(test)


# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------


def build_model(n_features: int, n_classes: int, hidden: int, layers: int,
                dropout: float):
    import torch
    import torch.nn as nn

    class PoseBiLSTM(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.norm = nn.LayerNorm(n_features)
            self.lstm = nn.LSTM(
                n_features, hidden, num_layers=layers, batch_first=True,
                bidirectional=True, dropout=dropout if layers > 1 else 0.0,
            )
            self.head = nn.Sequential(
                nn.Dropout(dropout),
                nn.Linear(hidden * 4, 128),   # mean and max pooling concatenated
                nn.ReLU(),
                nn.Dropout(dropout),
                nn.Linear(128, n_classes),
            )

        def forward(self, x):
            x = self.norm(x)
            out, _ = self.lstm(x)
            pooled = torch.cat([out.mean(dim=1), out.max(dim=1).values], dim=1)
            return self.head(pooled)

    return PoseBiLSTM()


# --------------------------------------------------------------------------
# Training
# --------------------------------------------------------------------------


def run_dir(run_name: str) -> Path:
    return tc.work() / "training" / run_name


def evaluate(model, loader, device, n_classes: int):
    import torch

    model.eval()
    correct = total = 0
    loss_sum = 0.0
    cm = np.zeros((n_classes, n_classes), dtype=np.int64)
    vid_logits: Dict[int, np.ndarray] = {}
    vid_true: Dict[int, int] = {}
    import torch.nn.functional as F

    with torch.no_grad():
        for xb, yb, vb in loader:
            xb, yb = xb.to(device), yb.to(device)
            logits = model(xb)
            loss_sum += float(F.cross_entropy(logits, yb, reduction="sum"))
            pred = logits.argmax(1)
            correct += int((pred == yb).sum())
            total += len(yb)
            for t, p in zip(yb.cpu().numpy(), pred.cpu().numpy()):
                cm[t, p] += 1
            probs = F.softmax(logits, dim=1).cpu().numpy()
            for v, pr, t in zip(vb.numpy(), probs, yb.cpu().numpy()):
                vid_logits[int(v)] = vid_logits.get(int(v), 0) + pr
                vid_true[int(v)] = int(t)

    # Video-level accuracy: average the window predictions for each clip.
    # This is the number that matters, because deployment classifies a clip,
    # not an isolated window.
    vid_correct = sum(1 for v, pr in vid_logits.items()
                      if int(np.argmax(pr)) == vid_true[v])
    vid_total = len(vid_logits)

    from sklearn.metrics import f1_score
    y_true = np.repeat(np.arange(n_classes), cm.sum(axis=1))
    y_pred = np.concatenate([np.repeat(np.arange(n_classes), row) for row in cm])
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))

    return {
        "loss": loss_sum / max(total, 1),
        "window_acc": correct / max(total, 1),
        "video_acc": vid_correct / max(vid_total, 1),
        "macro_f1": macro_f1,
        "confusion": cm,
    }


def plot_history(history: List[dict], out_png: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ep = [h["epoch"] for h in history]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].plot(ep, [h["train_loss"] for h in history], label="train")
    ax[0].plot(ep, [h["val_loss"] for h in history], label="validation")
    ax[0].set_xlabel("epoch"); ax[0].set_ylabel("cross entropy loss")
    ax[0].set_title("Loss"); ax[0].legend(); ax[0].grid(alpha=0.3)

    ax[1].plot(ep, [h["val_window_acc"] for h in history], label="window accuracy")
    ax[1].plot(ep, [h["val_video_acc"] for h in history], label="video accuracy")
    ax[1].plot(ep, [h["val_macro_f1"] for h in history], label="macro F1")
    ax[1].set_xlabel("epoch"); ax[1].set_ylabel("score")
    ax[1].set_title("Validation"); ax[1].legend(); ax[1].grid(alpha=0.3)

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def plot_confusion(cm: np.ndarray, classes: List[str], out_png: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    with np.errstate(invalid="ignore"):
        norm = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1)
    size = max(7.0, 0.45 * len(classes) + 3)
    fig, ax = plt.subplots(figsize=(size, size * 0.9))
    im = ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(classes)))
    ax.set_yticks(range(len(classes)))
    ax.set_xticklabels(classes, rotation=90, fontsize=7)
    ax.set_yticklabels(classes, fontsize=7)
    ax.set_xlabel("predicted"); ax.set_ylabel("true")
    ax.set_title("Confusion matrix (row normalised)")
    if len(classes) <= 14:
        for i in range(len(classes)):
            for j in range(len(classes)):
                if cm[i, j]:
                    ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                            fontsize=7,
                            color="white" if norm[i, j] > 0.5 else "black")
    fig.colorbar(im, fraction=0.046)
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def write_report(run: Path, classes: List[str], test: dict,
                 history: List[dict], cfg: dict) -> None:
    cm = test["confusion"]
    lines = [
        "# Exercise classification from pose sequences", "",
        f"Model: {cfg['layers']}-layer bidirectional LSTM, hidden {cfg['hidden']}, "
        f"window {cfg['window']} frames, stride {cfg['stride']}.", "",
        f"Classes: {len(classes)}. Chance accuracy is "
        f"{100.0 / len(classes):.1f} percent.", "",
        "Split is by video, so no window from a test clip was ever seen in "
        "training. Video accuracy averages the window predictions across a "
        "clip, which is what deployment would do.", "",
        "## Test set", "",
        f"- Window accuracy: **{test['window_acc'] * 100:.1f}%**",
        f"- Video accuracy: **{test['video_acc'] * 100:.1f}%**",
        f"- Macro F1: **{test['macro_f1']:.3f}**", "",
        "## Per class", "",
        "| Class | Support | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|",
    ]
    for i, c in enumerate(classes):
        tp = cm[i, i]
        sup = cm[i].sum()
        pred = cm[:, i].sum()
        prec = tp / pred if pred else 0.0
        rec = tp / sup if sup else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        lines.append(f"| {c} | {sup} | {prec:.2f} | {rec:.2f} | {f1:.2f} |")

    if history:
        best = max(history, key=lambda h: h["val_macro_f1"])
        lines += ["", "## Training", "",
                  f"- Epochs run: {len(history)}",
                  f"- Best validation macro F1: {best['val_macro_f1']:.3f} "
                  f"at epoch {best['epoch']}",
                  f"- Final training loss: {history[-1]['train_loss']:.4f}",
                  f"- Final validation loss: {history[-1]['val_loss']:.4f}"]

    lines += ["", "## Comparison with the single-frame VLM", "",
              "Qwen2-VL classified the same exercise set from one skeleton "
              "overlay frame at 44.7 percent. A single frame cannot separate "
              "movements that differ only in their trajectory, which is why "
              "the architecture does not rely on the VLM for exercise "
              "identity. The figures above are the temporal alternative."]

    (run / "report.md").write_text("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-name", default="bilstm_v1")
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--window", type=int, default=64)
    ap.add_argument("--stride", type=int, default=16)
    ap.add_argument("--hidden", type=int, default=128)
    ap.add_argument("--layers", type=int, default=2)
    ap.add_argument("--dropout", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-videos-per-class", type=int, default=8)
    ap.add_argument("--min-frames", type=int, default=32)
    ap.add_argument("--val-frac", type=float, default=0.15)
    ap.add_argument("--test-frac", type=float, default=0.15)
    ap.add_argument("--prep-only", action="store_true")
    ap.add_argument("--rebuild-cache", action="store_true")
    ap.add_argument("--evaluate-only", action="store_true")
    args = ap.parse_args()

    tc.ensure_dirs()
    (tc.work() / "training").mkdir(parents=True, exist_ok=True)

    if args.rebuild_cache or not cache_path().exists():
        print("Building feature cache ...")
        build_cache(args.min_videos_per_class, args.min_frames)
    if args.prep_only:
        return

    cache = load_cache()
    classes = cache["classes"]
    n_classes = len(classes)
    labels = cache["labels"]
    print(f"\n{n_classes} classes, {len(labels)} videos. "
          f"Chance accuracy {100.0 / n_classes:.1f}%.")

    tr_idx, va_idx, te_idx = split_by_video(labels, args.seed,
                                            args.val_frac, args.test_frac)
    print(f"Videos: {len(tr_idx)} train, {len(va_idx)} val, {len(te_idx)} test.")

    Xtr, ytr, vtr = make_windows(cache, tr_idx, args.window, args.stride)
    Xva, yva, vva = make_windows(cache, va_idx, args.window, args.window)
    Xte, yte, vte = make_windows(cache, te_idx, args.window, args.window)
    print(f"Windows: {len(Xtr)} train, {len(Xva)} val, {len(Xte)} test.\n")

    import torch
    from torch.utils.data import DataLoader, TensorDataset

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Device: {device}")
    torch.manual_seed(args.seed)

    def loader(X, y, v, shuffle):
        ds = TensorDataset(torch.from_numpy(X), torch.from_numpy(y),
                           torch.from_numpy(v))
        return DataLoader(ds, batch_size=args.batch_size, shuffle=shuffle,
                          num_workers=0, drop_last=False)

    dl_tr = loader(Xtr, ytr, vtr, True)
    dl_va = loader(Xva, yva, vva, False)
    dl_te = loader(Xte, yte, vte, False)

    model = build_model(N_FEATURES, n_classes, args.hidden,
                        args.layers, args.dropout).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs)

    # Class weights: the dataset is unbalanced, from 25 videos to 82.
    counts = np.bincount(ytr, minlength=n_classes).astype(np.float64)
    weights = torch.tensor((counts.sum() / np.maximum(counts, 1)) ** 0.5,
                           dtype=torch.float32, device=device)
    weights = weights / weights.mean()
    import torch.nn.functional as F

    run = run_dir(args.run_name)
    run.mkdir(parents=True, exist_ok=True)
    (run / "config.json").write_text(json.dumps(vars(args), indent=2))

    history: List[dict] = []
    start_epoch = 1
    best_f1 = -1.0

    last_ckpt = run / "last.pt"
    if last_ckpt.exists() and not args.evaluate_only:
        state = torch.load(last_ckpt, map_location=device, weights_only=False)
        model.load_state_dict(state["model"])
        opt.load_state_dict(state["optimizer"])
        sched.load_state_dict(state["scheduler"])
        history = state["history"]
        start_epoch = state["epoch"] + 1
        best_f1 = state.get("best_f1", -1.0)
        print(f"Resumed from epoch {state['epoch']}.\n")

    if args.evaluate_only:
        best_ckpt = run / "best.pt"
        if not best_ckpt.exists():
            raise SystemExit(f"No checkpoint at {best_ckpt}")
        state = torch.load(best_ckpt, map_location=device, weights_only=False)
        model.load_state_dict(state["model"])
        history = state.get("history", [])
    else:
        for epoch in range(start_epoch, args.epochs + 1):
            model.train()
            t0 = time.time()
            run_loss = seen = 0
            for xb, yb, _ in dl_tr:
                xb, yb = xb.to(device), yb.to(device)
                opt.zero_grad()
                loss = F.cross_entropy(model(xb), yb, weight=weights)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
                opt.step()
                run_loss += float(loss) * len(yb)
                seen += len(yb)
            sched.step()

            va = evaluate(model, dl_va, device, n_classes)
            rec = {
                "epoch": epoch,
                "train_loss": run_loss / max(seen, 1),
                "val_loss": va["loss"],
                "val_window_acc": va["window_acc"],
                "val_video_acc": va["video_acc"],
                "val_macro_f1": va["macro_f1"],
                "seconds": round(time.time() - t0, 1),
            }
            history.append(rec)

            ckpt = {"model": model.state_dict(),
                    "optimizer": opt.state_dict(),
                    "scheduler": sched.state_dict(),
                    "epoch": epoch, "history": history,
                    "best_f1": best_f1, "classes": classes}
            torch.save(ckpt, run / "last.pt.tmp")
            os.replace(run / "last.pt.tmp", run / "last.pt")
            if va["macro_f1"] > best_f1:
                best_f1 = va["macro_f1"]
                ckpt["best_f1"] = best_f1
                torch.save(ckpt, run / "best.pt.tmp")
                os.replace(run / "best.pt.tmp", run / "best.pt")
            (run / "history.json").write_text(json.dumps(history, indent=2))

            print(f"epoch {epoch:>3}/{args.epochs}  "
                  f"train {rec['train_loss']:.4f}  val {rec['val_loss']:.4f}  "
                  f"win {va['window_acc'] * 100:5.1f}%  "
                  f"vid {va['video_acc'] * 100:5.1f}%  "
                  f"F1 {va['macro_f1']:.3f}  {rec['seconds']:.0f}s"
                  + ("  *best" if va['macro_f1'] >= best_f1 else ""))

        best = torch.load(run / "best.pt", map_location=device, weights_only=False)
        model.load_state_dict(best["model"])

    te = evaluate(model, dl_te, device, n_classes)
    print(f"\nTest: window {te['window_acc'] * 100:.1f}%  "
          f"video {te['video_acc'] * 100:.1f}%  macro F1 {te['macro_f1']:.3f}")

    if history:
        plot_history(history, run / "curves.png")
    plot_confusion(te["confusion"], classes, run / "confusion_matrix.png")
    np.savetxt(run / "confusion_matrix.csv", te["confusion"], fmt="%d",
               delimiter=",", header=",".join(classes), comments="")
    write_report(run, classes, te, history, vars(args))
    print(f"Written to {run}")


if __name__ == "__main__":
    main()