"""
make_rating_items.py
Level 3 of the evaluation protocol: build the blind rating round.

What it does
------------
1. Rebuilds the validated 80:20 form model (same gates, seed, split and
   target false positive rate as train_form_oneclass) and checks that its
   scores match the saved rep_scores.csv. If they do not match, it stops,
   because the sample would no longer follow the reported Level 2 results.
2. Sorts the test repetitions into four groups by their Level 2 outcome:
     TP  fault flagged       FN  fault missed
     TN  good rep passed     FP  good rep flagged
3. Draws the stratified sample (default 16 TP, 4 FN, 14 TN, up to 6 FP),
   split evenly across exercises and spread across videos.
4. For each item it does what the live pipeline does after a repetition:
   peak frame, privacy processing, the same context, Qwen2-VL with the rating
   prompt, the validator, and rule feedback when the reply fails.
5. Writes what the raters see (blind) and the key they must not see.

Nothing under work/form_model is written to. Everything goes to --out.

Output (default <good-root>/work/rating_round/)
------------------------------------------------
  rating_sheet_rater_A.xlsx   one copy per rater, pictures embedded
  rating_sheet_rater_B.xlsx
  rating_items.csv            the same blind table, for Google Sheets
  media/R01_strip.jpg         start, peak and end frames, face masked
  media/R01_clip.mp4          the repetition itself, face masked
  rating_key.csv              group, source, score, reasons, video. KEEP FROM RATERS
  model_inputs/R01.jpg        the exact image the language model saw
  prompt_used.txt             the rating prompt, for the report
  sample_plan.csv             the drawn sample; a rerun reuses it
  cache/R01.json              one result per item; a rerun resumes

Usage
-----
python make_rating_items.py --good-root <...> --bad-root <...> ^
    --manifest <...>\\validation_manifest.csv --plan-only
python make_rating_items.py --good-root <...> --bad-root <...> ^
    --manifest <...>\\validation_manifest.csv --vlm qwen
"""

from __future__ import annotations

import argparse
import inspect
import json
import os
import sys
import time
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
# The pipeline modules live in the code folder. Look next to this script,
# then in THESIS_CODE, then in the current folder.
for _d in (HERE, os.environ.get("THESIS_CODE"), Path.cwd()):
    if _d and (Path(_d) / "thesis_common.py").exists():
        if str(_d) not in sys.path:
            sys.path.insert(0, str(_d))
        break
else:
    raise SystemExit("thesis_common.py not found. Put this script in the code folder "
                     "(E:\\G12\\G12\\code) or run it from there.")

import thesis_common as tc  # noqa: E402
import live_pipeline as lp  # noqa: E402
import train_form_oneclass as tfo  # noqa: E402
from train_form_oneclass import (  # noqa: E402
    FEATURES, MahalanobisModel, apply_gates, attach_manifest, load_reps,
    split_by_video,
)


def load_good(root: Path) -> pd.DataFrame:
    """Correct-form reps only, exactly as the validated run loads them."""
    if "exclude_incorrect" in inspect.signature(load_reps).parameters:
        return load_reps(root, exclude_incorrect=True)
    print("[warn] this train_form_oneclass.load_reps has no exclude_incorrect; "
          "bad-source reps under the good root would not be removed.")
    return load_reps(root)


def load_bad(root: Path, manifest: Path) -> pd.DataFrame:
    """Incorrect reps with labels, matched through the source index."""
    reps = load_reps(root)
    if hasattr(tfo, "build_source_index"):
        return attach_manifest(reps, manifest, tfo.build_source_index(root))
    print("[warn] this train_form_oneclass has no build_source_index; "
          "labels are matched by file stem only.")
    return attach_manifest(reps, manifest)


def fault_reps(bad: pd.DataFrame) -> pd.DataFrame:
    """Labelled, measurable faults only. Unlabelled and control reps are out."""
    if "fault_group" in bad.columns:
        return bad[bad["fault_group"] == "fault"]
    code = bad["fault_type_code"].astype("string").str.strip()
    return bad[code.notna() & (code != "") & (code != "not_measurable")]

# The live prompt plus one sentence on why the fault matters over time
# (needed for rating dimension D3). Every item uses this same prompt.
RATING_PROMPT = (
    "You are a fitness coach reviewing one repetition. The image shows the "
    "athlete at the peak of the repetition with the detected skeleton drawn "
    "on top; the face may be hidden for privacy. A measurement system has "
    "ALREADY analysed this repetition and compared it with correct-form "
    "repetitions:\n\n{context}\n\n"
    "Write three sentences.\n"
    "First, write one sentence about the MEASUREMENTS ONLY. If any metric is "
    "listed as outside the reference, name it and give one correction. If "
    "none are, say the form matched correct technique.\n"
    "Second, write one sentence about what you can SEE in the image: body "
    "alignment, posture, or setup relative to the equipment.\n"
    "Third, write one sentence on why this matters over time. If a metric is "
    "listed as outside the reference, say briefly and cautiously what "
    "repeating it could lead to, such as less work for the target muscle or "
    "extra load on a joint. If none are, say why keeping this form is "
    "worthwhile. Do not name any injury, diagnosis or medical condition.\n\n"
    "Rules: never state a number. Never judge a metric yourself; only repeat "
    "the verdict given above. Do not describe fingers, palms, grip width or "
    "feet. Do not contradict yourself. Speak directly to the athlete."
)

GROUPS = ["TP", "FN", "TN", "FP"]
GROUP_NAME = {"TP": "fault flagged", "FN": "fault missed",
              "TN": "good rep passed", "FP": "good rep flagged"}
VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
SHEET_COLUMNS = ["item_id", "exercise", "picture", "clip", "feedback_text",
                 "fault_present", "fault_type", "D1", "D2", "D3", "D4", "comment"]


# --------------------------------------------------------------------------
# 1. Rebuild the validated model and sort the test reps
# --------------------------------------------------------------------------


def rebuild_groups(ex: str, args, good_all: pd.DataFrame,
                   bad_all: pd.DataFrame) -> Optional[Dict]:
    from sklearn.preprocessing import StandardScaler

    good = good_all[good_all["exercise"] == ex].copy()
    bad = bad_all[bad_all["exercise"] == ex].copy()
    allow_missing = getattr(args, "allow_missing_frontality", False)
    good, _ = apply_gates(good, args.min_conf, args.min_frontality,
                          args.max_frontality, allow_missing)
    bad, _ = apply_gates(bad, args.min_conf, args.min_frontality,
                         args.max_frontality, allow_missing)
    if good.empty:
        print(f"[skip] {ex}: no correct-form reps after gating.")
        return None

    train_v, test_v = split_by_video(good["video_id"].tolist(), args.train_frac, args.seed)
    good_tr = good[good["video_id"].isin(train_v)]
    good_te = good[good["video_id"].isin(test_v)]
    bad_fault = fault_reps(bad)

    scaler = StandardScaler().fit(good_tr[FEATURES].to_numpy(float))
    model = MahalanobisModel().fit(scaler.transform(good_tr[FEATURES].to_numpy(float)))
    s_tr = model.score(scaler.transform(good_tr[FEATURES].to_numpy(float)))
    threshold = float(np.quantile(s_tr, 1.0 - args.target_fpr))

    det = lp.FormDetector({
        "exercise": ex, "features": list(FEATURES),
        "scaler_mean": scaler.mean_.tolist(), "scaler_scale": scaler.scale_.tolist(),
        "mu": model.mu.tolist(), "prec": model.prec.tolist(),
        "threshold": threshold, "target_fpr": args.target_fpr,
        "n_reps": len(good_tr), "n_videos": len(train_v),
    })

    parts = []
    for label, df, root in (("good_heldout", good_te, args.good_root),
                            ("bad_fault", bad_fault, args.bad_root)):
        if df.empty:
            continue
        d = df.copy()
        d["set"] = label
        d["root"] = str(root)
        d["score"] = model.score(scaler.transform(d[FEATURES].to_numpy(float)))
        d["flagged"] = d["score"] > threshold
        parts.append(d)
    test = pd.concat(parts, ignore_index=True)
    is_bad = test["set"] == "bad_fault"
    test["group"] = np.select(
        [is_bad & test["flagged"], is_bad & ~test["flagged"],
         ~is_bad & ~test["flagged"], ~is_bad & test["flagged"]], GROUPS, default="")

    check_against_saved(ex, test, args)
    return {"detector": det, "test": test}


def check_against_saved(ex: str, test: pd.DataFrame, args) -> None:
    """The rebuilt model must reproduce the validated scores exactly."""
    saved_p = args.form_model_dir / ex / "rep_scores.csv"
    if not saved_p.exists():
        nested = args.form_model_dir / ex / ex / "rep_scores.csv"
        if nested.exists():
            saved_p = nested
    if not saved_p.exists():
        print(f"  [warn] {saved_p} not found; cannot confirm the rebuild matches "
              "the reported Level 2 results.")
        return
    saved = pd.read_csv(saved_p)
    keys = ["video_id", "rep_index", "set"]
    j = test[keys + ["score", "flagged"]].merge(
        saved[keys + ["score", "flagged"]], on=keys, how="outer",
        suffixes=("_new", "_saved"), indicator=True)
    j = j[j["set"].isin(["good_heldout", "bad_fault"])]
    only_one_side = int((j["_merge"] != "both").sum())
    both = j[j["_merge"] == "both"]
    diff = float((both["score_new"] - both["score_saved"]).abs().max()) if len(both) else 0.0
    flips = int((both["flagged_new"].astype(bool) != both["flagged_saved"].astype(bool)).sum())
    if only_one_side or flips or diff > 1e-4:
        msg = (f"{ex}: rebuild does not match rep_scores.csv "
               f"({only_one_side} reps on one side only, {flips} flag changes, "
               f"max score difference {diff:.4g}). Check that --good-root, "
               "--bad-root, --manifest and the gate settings are the ones used "
               "for the reported run.")
        if args.force:
            print("  [warn] " + msg + " Continuing because of --force.")
        else:
            raise SystemExit("[stop] " + msg + " Use --force to continue anyway.")
    else:
        print(f"  rebuild matches rep_scores.csv ({len(both)} test reps, "
              f"max score difference {diff:.1g})")


# --------------------------------------------------------------------------
# 2. Stratified sample, spread across videos
# --------------------------------------------------------------------------


def spread_pick(df: pd.DataFrame, n: int, rng) -> pd.DataFrame:
    """Random reps, but at most one per video until every video has given one."""
    if n <= 0 or df.empty:
        return df.iloc[0:0]
    d = df.sample(frac=1.0, random_state=int(rng.integers(1 << 31)))
    d = d.assign(_k=d.groupby("video_id").cumcount()).sort_values("_k", kind="stable")
    return d.head(n).drop(columns="_k")


def draw_group(pools: Dict[str, pd.DataFrame], total: int, rng) -> pd.DataFrame:
    """Split `total` evenly across exercises; top up from others if one runs short."""
    exs = list(pools)
    want = {e: total // len(exs) + (1 if i < total % len(exs) else 0)
            for i, e in enumerate(exs)}
    picked = {e: spread_pick(pools[e], want[e], rng) for e in exs}
    short = total - sum(len(p) for p in picked.values())
    for e in exs:
        if short <= 0:
            break
        rest = pools[e][~pools[e]["uid"].isin(picked[e]["uid"])]
        add = spread_pick(rest, short, rng)
        picked[e] = pd.concat([picked[e], add])
        short -= len(add)
    return pd.concat(list(picked.values()), ignore_index=True)


def make_plan(groups_by_ex: Dict[str, Dict], args) -> pd.DataFrame:
    rng = np.random.default_rng(args.sample_seed)
    quota = {"TP": args.n_tp, "FN": args.n_fn, "TN": args.n_tn, "FP": args.n_fp}

    print("\nTest reps by group (these should match the report):")
    print(f"  {'exercise':<24}" + "".join(f"{g:>6}" for g in GROUPS))
    for ex, g in groups_by_ex.items():
        c = g["test"]["group"].value_counts()
        print(f"  {ex:<24}" + "".join(f"{int(c.get(k, 0)):>6}" for k in GROUPS))

    print("\nOf those, reps whose source video was found on this machine:")
    print(f"  {'exercise':<24}" + "".join(f"{g:>6}" for g in GROUPS))
    missing = []
    for ex, g in groups_by_ex.items():
        t = g["test"]
        ok = t[t["video_path"] != ""]["group"].value_counts()
        print(f"  {ex:<24}" + "".join(f"{int(ok.get(k, 0)):>6}" for k in GROUPS))
        missing.append(t[t["video_path"] == ""])
    missing = pd.concat(missing)
    if len(missing):
        vids = missing.drop_duplicates("video_id")
        print(f"\n  {len(vids)} source video(s) not found. First few, as the stage 1 "
              "markers record them:")
        for r in vids.head(8).itertuples():
            print(f"    {r.exercise}: {r.marker_source}")
        print("  Put those clips on this machine and pass their folder with --video-dirs. "
              "Reps without a video are left out of the sample.")

    drawn = []
    for grp in GROUPS:
        pools = {ex: g["test"][(g["test"]["group"] == grp) & (g["test"]["video_path"] != "")]
                 for ex, g in groups_by_ex.items()}
        got = draw_group(pools, quota[grp], rng)
        if len(got) < quota[grp]:
            print(f"  [note] {grp}: only {len(got)} available, wanted {quota[grp]}")
        drawn.append(got)
    plan = pd.concat(drawn, ignore_index=True)
    plan = plan.sample(frac=1.0, random_state=int(rng.integers(1 << 31))).reset_index(drop=True)
    plan.insert(0, "item_id", [f"R{i + 1:02d}" for i in range(len(plan))])

    print("\nDrawn sample:")
    print(plan.groupby(["group", "exercise"]).size().to_string())
    print(f"  total {len(plan)} items")
    return plan


# --------------------------------------------------------------------------
# 3. Frames and media
# --------------------------------------------------------------------------


class VideoFinder:
    """
    Find a source video. First the path in the stage 1 marker; if that file is
    not on this machine (for example a /root/.cache/kagglehub path from Colab),
    search --video-dirs by exercise folder and file name. An ambiguous match is
    refused rather than guessed, since a wrong file would show the wrong rep.
    """

    def __init__(self, dirs: List[Path]):
        self.dirs = [Path(d) for d in dirs]
        self.idx: Optional[Dict[str, Dict]] = None

    def _index(self) -> None:
        self.idx = {"pair": {}, "name": {}, "slug": {}}
        for d in self.dirs:
            if not d.exists():
                print(f"[warn] --video-dirs folder not found: {d}")
                continue
            for p in d.rglob("*"):
                if p.suffix.lower() in VIDEO_EXTS and p.is_file():
                    self.idx["pair"].setdefault((tc.slugify(p.parent.name), p.name.lower()), []).append(p)
                    self.idx["name"].setdefault(p.name.lower(), []).append(p)
                    self.idx["slug"].setdefault(tc.slugify(p.stem), []).append(p)
        n = sum(len(v) for v in self.idx["name"].values())
        print(f"[videos] {n} video files indexed under --video-dirs")

    def find(self, meta: Dict, video_id: str, exercise: str) -> Optional[Path]:
        src = str(meta.get("source_path") or "")
        if src and Path(src).exists():
            return Path(src)
        if self.idx is None:
            self._index()
        if src:
            sp = PureWindowsPath(src) if "\\" in src else PurePosixPath(src)
            hit = self.idx["pair"].get((tc.slugify(sp.parent.name), sp.name.lower()), [])
            if len(hit) == 1:
                return hit[0]
            hit = self.idx["name"].get(sp.name.lower(), [])
            if len(hit) == 1:
                return hit[0]
        tail = video_id.split("__")[-1]
        hit = [p for p in self.idx["slug"].get(tail, [])
               if tc.slugify(p.parent.name) == exercise]
        return hit[0] if len(hit) == 1 else None


def keypoints_path(root: Path, ex: str, vid: str) -> Path:
    return Path(root) / "work" / "keypoints" / ex / f"{vid}.csv.gz"


def attach_videos(test: pd.DataFrame, finder: VideoFinder) -> pd.DataFrame:
    """Resolve the source video of every test rep before anything is sampled."""
    paths, srcs = {}, {}
    for root, ex, vid in test[["root", "exercise", "video_id"]].drop_duplicates().itertuples(index=False):
        kp = keypoints_path(Path(root), ex, vid)
        meta = tc.read_marker(kp) if kp.exists() else {}
        v = finder.find(meta, vid, ex) if kp.exists() else None
        paths[(root, ex, vid)] = str(v) if v else ""
        srcs[(root, ex, vid)] = "no keypoint file" if not kp.exists() else \
            str(meta.get("source_path") or "no source_path in marker")
    key = list(zip(test["root"], test["exercise"], test["video_id"]))
    test = test.copy()
    test["video_path"] = [paths[k] for k in key]
    test["marker_source"] = [srcs[k] for k in key]
    return test


def load_keypoints(root: Path, ex: str, vid: str):
    path = keypoints_path(root, ex, vid)
    if not path.exists():
        raise FileNotFoundError(f"keypoints not found: {path}")
    return pd.read_csv(path), tc.read_marker(path)


def kp_row_of(rec) -> List[float]:
    """Keypoint file row -> the [det_conf, x, y, c, ...] list the live code uses."""
    return [float(v) for v in rec[1:]]


def read_span(video: Path, f0: int, f1: int) -> Dict[int, np.ndarray]:
    import cv2
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open {video}")
    cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
    start = int(round(cap.get(cv2.CAP_PROP_POS_FRAMES)))
    if start != f0:  # seeking not honoured: read from the beginning
        cap.release()
        cap = cv2.VideoCapture(str(video))
        start = 0
    frames = {}
    i = start
    while i <= f1:
        ok, img = cap.read()
        if not ok:
            break
        if i >= f0:
            frames[i] = img
        i += 1
    cap.release()
    return frames


def scaled(img, kp, max_w: int):
    import cv2
    h, w = img.shape[:2]
    s = min(1.0, max_w / float(w))
    if s < 1.0:
        img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    if kp is not None:
        kp = list(kp)
        for k in range(17):
            kp[1 + 3 * k] *= s
            kp[2 + 3 * k] *= s
    return img, kp


def rater_view(img, kp, privacy: str):
    """What the raters see: the real image, face masked, no skeleton or verdict."""
    out = img.copy()
    return out if privacy == "raw" else lp.mask_face(out, kp)


def build_media(item: Dict, kp_df: pd.DataFrame, video: Path, out: Path,
                privacy: str, clips: bool) -> Dict:
    import cv2
    frames_col = kp_df["frame"].to_numpy()
    pos = {k: int(item[f"{k}_frame"]) for k in ("start", "peak", "end")}
    vf = {k: int(frames_col[min(p, len(frames_col) - 1)]) for k, p in pos.items()}
    kp_at = {int(r[0]): kp_row_of(r) for r in kp_df.itertuples(index=False, name=None)}

    imgs = read_span(video, vf["start"], vf["end"])
    if vf["peak"] not in imgs:
        raise RuntimeError(f"could not read frame {vf['peak']} of {video}")

    # model input: exactly as the live pipeline renders it
    peak_img, peak_kp = scaled(imgs[vf["peak"]], kp_at.get(vf["peak"]), 640)
    shown = lp.render_for_vlm(peak_img, peak_kp, privacy)
    model_img = out / "model_inputs" / f"{item['item_id']}.jpg"
    cv2.imwrite(str(model_img), shown, [cv2.IMWRITE_JPEG_QUALITY, 90])

    # rater strip: start | peak | end
    tiles = []
    for k in ("start", "peak", "end"):
        f = vf[k] if vf[k] in imgs else min(imgs, key=lambda x: abs(x - vf[k]))
        im, kp = scaled(imgs[f], kp_at.get(f), 640)
        im = rater_view(im, kp, privacy)
        h = 360
        im = cv2.resize(im, (int(im.shape[1] * h / im.shape[0]), h))
        cv2.rectangle(im, (0, 0), (90, 30), (0, 0, 0), -1)
        cv2.putText(im, k, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        tiles.append(im)
    strip = out / "media" / f"{item['item_id']}_strip.jpg"
    cv2.imwrite(str(strip), cv2.hconcat(tiles), [cv2.IMWRITE_JPEG_QUALITY, 88])

    clip_name = ""
    if clips:
        fps = float(item.get("fps") or 30.0)
        first = scaled(imgs[min(imgs)], None, 640)[0]
        clip = out / "media" / f"{item['item_id']}_clip.mp4"
        vw = cv2.VideoWriter(str(clip), cv2.VideoWriter_fourcc(*"mp4v"), fps,
                             (first.shape[1], first.shape[0]))
        last_kp = None
        for f in sorted(imgs):
            last_kp = kp_at.get(f, last_kp)
            im, kp = scaled(imgs[f], last_kp, 640)
            vw.write(rater_view(im, kp, privacy))
        vw.release()
        clip_name = clip.name

    return {"strip": strip.name, "clip": clip_name, "model_image": model_img,
            "video_frames": vf}


# --------------------------------------------------------------------------
# 4. Feedback
# --------------------------------------------------------------------------


def make_feedback(item: Dict, m: Dict, det, reference, ask, image: Path) -> Dict:
    verdict = det.score(m)
    context = lp.build_context(item["exercise"], int(item["rep_index"]), m, verdict, reference)
    prompt = RATING_PROMPT.format(context=context)
    rules = lp.rule_feedback(verdict)
    rec = {"score_live": verdict["score"], "flagged_live": verdict["flagged"],
           "reasons": verdict["reasons"], "context": context}
    if ask is None:
        rec.update({"feedback": rules, "source": "rules", "n_attempts": 0, "attempts": []})
        return rec
    t0 = time.time()
    try:
        from validator import generate_validated
        res = generate_validated(ask, image, prompt, context)
        if res["source"] == "fallback":
            res["feedback"] = rules  # same rule text the live pipeline shows
    except Exception as e:
        res = {"feedback": rules, "source": "error", "n_attempts": 0,
               "attempts": [], "error": f"{type(e).__name__}: {e}"}
    res["vlm_seconds"] = round(time.time() - t0, 2)
    rec.update(res)
    return rec


# --------------------------------------------------------------------------
# 5. Sheets
# --------------------------------------------------------------------------

INSTRUCTIONS = [
    ("How to rate", ""),
    ("1", "Rate on your own. Do not discuss items with the other rater until both are done."),
    ("2", "For each row, look at the picture (start, peak and end of one repetition). "
          "Open the clip file in the media folder if you need to see the movement."),
    ("3", "fault_present: is there a form fault in this repetition? Yes, No or Not sure. "
          "fault_type: name it in a few words if Yes."),
    ("4", "Then score the feedback text from 1 to 5 on the four questions below. "
          "Higher is always better."),
    ("5", "Add a comment if something stands out. About 2 minutes per row."),
    ("", ""),
    ("Score", "Meaning"),
    ("5", "Fully correct, relevant and well grounded"),
    ("4", "Mostly correct and relevant"),
    ("3", "Partially correct, with noticeable limitations"),
    ("2", "Mostly incorrect"),
    ("1", "Completely incorrect or irrelevant"),
    ("", ""),
    ("Question", "What you ask yourself"),
    ("D1 Relevance", "Does it address the fault actually present in this repetition, "
                     "or correctly say there is none?"),
    ("D2 Correctness", "Are the explanation and the correction biomechanically right?"),
    ("D3 Consequences", "Does it say why the fault matters over time, accurately and "
                        "without overreach? (5 = accurate and proportionate, "
                        "1 = wrong, alarmist or medical claims)"),
    ("D4 Grounding", "Is every claim supported by what you see and what was measured? "
                     "(5 = no unsupported claims, 1 = mostly made up)"),
]


def write_xlsx(rows: List[Dict], out: Path, rater: str) -> Path:
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    from PIL import Image as PILImage

    wb = Workbook()
    ins = wb.active
    ins.title = "Instructions"
    ins["A1"] = f"Feedback rating sheet, rater {rater}"
    ins["A1"].font = Font(bold=True, size=14)
    for i, (a, b) in enumerate(INSTRUCTIONS, start=3):
        ins.cell(i, 1, a).font = Font(bold=a in ("How to rate", "Score", "Question"))
        ins.cell(i, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
    ins.column_dimensions["A"].width = 18
    ins.column_dimensions["B"].width = 100

    ws = wb.create_sheet("Ratings")
    ws.append(SHEET_COLUMNS)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDE6F0")
    widths = {"A": 8, "B": 18, "C": 62, "D": 16, "E": 48, "F": 13, "G": 22,
              "H": 6, "I": 6, "J": 6, "K": 6, "L": 30}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"

    dv_score = DataValidation(type="list", formula1='"1,2,3,4,5"', allow_blank=True)
    dv_fault = DataValidation(type="list", formula1='"Yes,No,Not sure"', allow_blank=True)
    ws.add_data_validation(dv_score)
    ws.add_data_validation(dv_fault)

    target_w = 440  # pixels
    for r, row in enumerate(rows, start=2):
        ws.append([row[c] if c != "picture" else "" for c in SHEET_COLUMNS])
        for cell in ws[r]:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        pic = out / "media" / row["picture"]
        if pic.exists():
            with PILImage.open(pic) as p:
                w, h = p.size
            img = XLImage(str(pic))
            img.width, img.height = target_w, int(h * target_w / w)
            ws.add_image(img, f"C{r}")
            ws.row_dimensions[r].height = img.height * 0.75 + 6
        dv_fault.add(f"F{r}")
        for col in ("H", "I", "J", "K"):
            dv_score.add(f"{col}{r}")

    for sheet in (ins, ws):
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
    wb.active = 1
    path = out / f"rating_sheet_rater_{rater}.xlsx"
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--good-root", required=True, type=Path)
    ap.add_argument("--bad-root", required=True, type=Path)
    ap.add_argument("--manifest", required=True, type=Path,
                    help="validation_manifest.csv with fault_type_code")
    ap.add_argument("--exercises", nargs="+", default=["lat_pulldown", "barbell_biceps_curl"])
    ap.add_argument("--form-model-dir", type=Path, default=None,
                    help="where rep_scores.csv lives; defaults to <good-root>/work/form_model")
    ap.add_argument("--out", type=Path, default=None,
                    help="defaults to <good-root>/work/rating_round")
    ap.add_argument("--video-dirs", nargs="*", type=Path, default=[],
                    help="folders to search if a source video has moved")
    ap.add_argument("--vlm", default="qwen", choices=["qwen", "llava", "none"])
    ap.add_argument("--privacy", default="masked", choices=["masked", "overlay", "skeleton", "raw"])
    ap.add_argument("--reference", type=Path, default=HERE / "exercise_reference.json")
    ap.add_argument("--n-tp", type=int, default=16)
    ap.add_argument("--n-fn", type=int, default=4)
    ap.add_argument("--n-tn", type=int, default=14)
    ap.add_argument("--n-fp", type=int, default=6)
    ap.add_argument("--sample-seed", type=int, default=7)
    ap.add_argument("--resample", action="store_true", help="ignore an existing sample_plan.csv")
    ap.add_argument("--plan-only", action="store_true", help="draw the sample and stop")
    ap.add_argument("--no-clips", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="continue even if the rebuild does not match rep_scores.csv")
    # must equal the settings of the reported train_form_oneclass run
    ap.add_argument("--train-frac", type=float, default=0.8)
    ap.add_argument("--target-fpr", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-conf", type=float, default=0.55)
    ap.add_argument("--min-frontality", type=float, default=0.30)
    ap.add_argument("--max-frontality", type=float, default=1.40)
    ap.add_argument("--allow-missing-frontality", action="store_true",
                    help="treat unrecorded frontality as pass, not as a bad viewpoint")
    ap.add_argument("--feature-set", choices=("full", "no_trunk"), default="full",
                    help="no_trunk removes trunk/shoulder columns for incomplete Stage 2 pools")
    args = ap.parse_args()

    global FEATURES
    if args.feature_set == "no_trunk":
        FEATURES = [f for f in FEATURES if f not in (
            "trunk_lean_mean_deg", "trunk_lean_max_deg",
            "trunk_lean_range_deg", "shoulder_swing_range_deg")]
        tfo.FEATURES = list(FEATURES)

    if not args.plan_only:
        import importlib.util
        need = {"openpyxl": "openpyxl", "PIL": "pillow", "cv2": "opencv-python"}
        lack = [pip for mod, pip in need.items() if importlib.util.find_spec(mod) is None]
        if lack:
            raise SystemExit(f"Missing in this Python: {', '.join(lack)}. "
                             f"Install with: pip install {' '.join(lack)}")
        if args.vlm != "none":
            try:
                import torch
                cuda = torch.cuda.is_available()
            except Exception:
                cuda = False
            if not cuda:
                raise SystemExit("No CUDA GPU in this Python. Activate the GPU venv "
                                 "before running with --vlm qwen.")

    args.form_model_dir = args.form_model_dir or args.good_root / "work" / "form_model"
    out = args.out or args.good_root / "work" / "rating_round"
    if out.resolve() == args.form_model_dir.resolve() or \
            args.form_model_dir.resolve() in out.resolve().parents:
        raise SystemExit("--out must not be inside the validated form_model folder.")
    for sub in ("media", "model_inputs", "cache"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    have = sorted(p.name for p in (args.good_root / "work" / "metrics").glob("*") if p.is_dir())
    missing = [e for e in args.exercises if e not in have]
    if missing:
        raise SystemExit(f"No metrics for {missing}. Exercises found: {have}. "
                         "Pass the right names with --exercises.")

    # -- groups and sample ---------------------------------------------------
    print("Rebuilding the validated form model ...")
    good_all = load_good(args.good_root)
    bad_all = load_bad(args.bad_root, args.manifest)
    groups = {}
    for ex in args.exercises:
        print(f"\n=== {ex} ===")
        g = rebuild_groups(ex, args, good_all, bad_all)
        if g:
            groups[ex] = g
    if not groups:
        raise SystemExit("No exercise could be rebuilt.")
    finder = VideoFinder(args.video_dirs)
    for ex, g in groups.items():
        g["test"]["uid"] = ex + "|" + g["test"]["video_id"] + "|" + \
            g["test"]["rep_index"].astype(str) + "|" + g["test"]["set"]
        g["test"] = attach_videos(g["test"], finder)

    plan_p = out / "sample_plan.csv"
    if plan_p.exists() and not args.resample:
        plan = pd.read_csv(plan_p)
        print(f"\nReusing {plan_p.name} ({len(plan)} items). Use --resample to draw again.")
        cur = pd.concat([g["test"] for g in groups.values()])
        lost = set(plan["uid"]) - set(cur["uid"])
        if lost:
            raise SystemExit(f"{len(lost)} planned reps no longer exist. Use --resample.")
    else:
        plan = make_plan(groups, args)
        keep = ["item_id", "uid", "exercise", "video_id", "rep_index", "set", "group",
                "fault_type_code", "score", "flagged", "root", "start_frame",
                "peak_frame", "end_frame", "fps", "video_path"]
        plan[[c for c in keep if c in plan.columns]].to_csv(plan_p, index=False)
        print(f"Sample written to {plan_p}")
    if args.plan_only:
        return

    # -- generation ----------------------------------------------------------
    (out / "prompt_used.txt").write_text(RATING_PROMPT, encoding="utf-8")
    ask = None
    if args.vlm != "none":
        ask, _ = lp.make_vlm(args.vlm)
    else:
        print("[note] --vlm none: rule feedback only. Use this for testing, not for rating.")

    lookup = pd.concat([g["test"] for g in groups.values()]).set_index("uid")
    refs = {ex: lp.load_reference(args.reference, ex) for ex in groups}
    done, failed = [], []

    for i, item in enumerate(plan.to_dict("records"), 1):
        cache_p = out / "cache" / f"{item['item_id']}.json"
        if cache_p.exists():
            rec = json.loads(cache_p.read_text(encoding="utf-8"))
            if rec.get("uid") == item["uid"] and rec.get("vlm") == args.vlm:
                done.append(rec)
                continue
        row = lookup.loc[item["uid"]]
        m = row.to_dict()
        ex = item["exercise"]
        tag = f"[{i}/{len(plan)}] {item['item_id']} {ex} {item['group']}"
        try:
            kp_df, meta = load_keypoints(Path(row["root"]), ex, item["video_id"])
            video = Path(row["video_path"]) if row["video_path"] else \
                finder.find(meta, item["video_id"], ex)
            if video is None or not video.exists():
                raise FileNotFoundError(
                    f"source video for {item['video_id']} not found "
                    f"(marker says {meta.get('source_path')}); pass --video-dirs")
            media = build_media(item, kp_df, video, out, args.privacy, not args.no_clips)
            fb = make_feedback(item, m, groups[ex]["detector"], refs[ex], ask,
                               media["model_image"])
        except Exception as e:
            print(f"{tag}  FAILED: {type(e).__name__}: {e}")
            failed.append(item["item_id"])
            continue

        rec = {**{k: item[k] for k in ("item_id", "uid", "exercise", "video_id",
                                       "rep_index", "set", "group")},
               "fault_type_code": row.get("fault_type_code"),
               "score": float(row["score"]), "flagged": bool(row["flagged"]),
               "video_path": str(video), "video_frames": media["video_frames"],
               "strip": media["strip"], "clip": media["clip"], "vlm": args.vlm,
               **{k: v for k, v in fb.items()}}
        if abs(rec["score_live"] - rec["score"]) > 1e-2 or rec["flagged_live"] != rec["flagged"]:
            print(f"{tag}  [warn] live scoring differs from the rebuilt model")
        cache_p.write_text(json.dumps(rec, indent=2, default=str), encoding="utf-8")
        done.append(rec)
        print(f"{tag}  {rec['source']:<8} {rec.get('vlm_seconds', 0):>5}s  "
              f"{rec['feedback'][:70]}")

    if failed:
        print(f"\n{len(failed)} item(s) failed: {', '.join(failed)}. "
              "Fix the cause and run the same command again; finished items are kept.")
    if not done:
        raise SystemExit("No items were generated.")

    # -- outputs -------------------------------------------------------------
    done.sort(key=lambda r: r["item_id"])
    blind = [{"item_id": r["item_id"],
              "exercise": r["exercise"].replace("_", " "),
              "picture": r["strip"], "clip": r["clip"],
              "feedback_text": r["feedback"],
              "fault_present": "", "fault_type": "",
              "D1": "", "D2": "", "D3": "", "D4": "", "comment": ""} for r in done]
    pd.DataFrame(blind, columns=SHEET_COLUMNS).to_csv(out / "rating_items.csv", index=False)
    for rater in ("A", "B"):
        write_xlsx(blind, out, rater)

    key = pd.DataFrame([{
        "item_id": r["item_id"], "exercise": r["exercise"], "group": r["group"],
        "group_meaning": GROUP_NAME[r["group"]], "expert_label": "fault"
        if r["set"] == "bad_fault" else "good", "fault_type_code": r["fault_type_code"],
        "score": round(r["score"], 3), "flagged": r["flagged"],
        "reasons": "; ".join(f"{x['feature']} {x['direction']}" for x in r["reasons"]),
        "source": r["source"], "n_attempts": r.get("n_attempts"),
        "rejections": "; ".join(",".join(a.get("violations", [])) for a in
                                r.get("attempts", []) if not a.get("ok")),
        "vlm_seconds": r.get("vlm_seconds"), "feedback_text": r["feedback"],
        "video_id": r["video_id"], "rep_index": r["rep_index"],
        "video_path": r["video_path"], "video_frames": json.dumps(r["video_frames"]),
    } for r in done])
    key.to_csv(out / "rating_key.csv", index=False)

    src = key["source"].value_counts().to_dict()
    print(f"\n{len(done)} items written to {out}")
    print(f"  feedback source: {src}")
    print("  send the raters: rating_sheet_rater_A.xlsx / _B.xlsx and the media folder")
    print("  keep to yourself: rating_key.csv, model_inputs, cache, sample_plan.csv")


if __name__ == "__main__":
    main()
