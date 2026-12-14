# G12 — Posture Analysis using Computer Vision Model & VLM

End-to-end form-feedback system for gym exercises. The project covers
**exactly nine exercises**: barbell biceps curl, bench press, deadlift, hammer
curl, lat pulldown, pull up, push up, shoulder press and squat. No other
exercise is part of the form-anomaly study.

## What the system does

1. **Pose estimation** — a pretrained YOLO pose model extracts keypoints from
   each video frame.
2. **Metric extraction** — angles, range of motion, trunk lean, shoulder
   swing, duration, tempo and peak velocity are computed per repetition.
3. **One-class detection** — Mahalanobis distance, one-class SVM and isolation
   forest are fitted on good repetitions only; incorrect repetitions are used
   exclusively for evaluation. An 80:20 split by video prevents near-duplicate
   leakage.
4. **Feedback** — a masked frame plus numeric detector context is sent to
   Qwen2-VL, and the reply is checked by a rule-based validator with a
   deterministic fallback.
5. **Blind rating protocol** — a stratified sample of flagged/missed/passed
   repetitions is packaged for two independent raters from the validated model
   (`work/rating_round_validated/`). The wide package is backup only.

The contribution is the integration, downstream model selection on
project-specific data, good-only fitting, and bounded evaluation that
separates **detection** from **attribution**. No foundation model was trained
from scratch.

## Results for the nine exercises

Canonical run: `work/form_model`, Mahalanobis model, threshold calibrated to
flag 5% of training repetitions. Every scored stage-2 clip is used; the
viewpoint gate accepts side views for push-up only.

| Exercise | Good reps (train/held) | Fault reps | Detection | Control flags | Held-out good FPR | Status |
|---|---:|---:|---:|---:|---:|---|
| Barbell biceps curl | 96 / 26 | 11 | **8/11** | n/a | 3/26 | Headline, underpowered (p = 0.083, corrected p = 0.167) |
| Bench press | 66 / 16 | 0 | n/a | 0/10 | 1/16 | No faults to evaluate; 1/16 held-out good flagged |
| Deadlift | 30 / 11 | 1 | 0/1 | 1/3 | 1/11 | Too few faults for a percentage claim |
| Hammer curl | 94 / 36 | 1 | 0/1 | n/a | 12/36 | Held-out false alarms too high |
| Lat pulldown | 53 / 6 | 11 | **10/11** | 3/6 | 1/6 | Headline (p = 0.004, corrected p = 0.009) |
| Pull up | 164 / 46 | 1 | 1/1 | 6/12 | 9/46 | Too few faults for a percentage claim |
| Push up | 267 / 28 | 4 | 4/4 | 0/1 | 2/28 | Usable after coverage fix |
| Shoulder press | 83 / 16 | 15 | 10/15 | 4/4 | 9/16 | Held-out false alarms and controls too high |
| Squat | 90 / 23 | 8 | 2/8 | n/a | 2/23 | Weak separation; counts only |

Only lat pulldown and barbell biceps curl have enough labelled faults for the
headline comparison. Counts are shown next to every rate, and no percentage is
reported for deadlift or pull up. Bench press has no fault repetitions, so its
detection is undefined. Hammer curl and shoulder press became measurable only
after the missing stage-2 clips were scored, and both then failed on held-out
good repetitions; those counts are reported above. The
pooled control floor is **14/36 (39%)**; the two-sided Fisher tests compare each
exercise's faults against that pooled set, with a Bonferroni correction for two
comparisons.

## Earlier sensitivity runs

These runs predate the canonical expanded run and are kept as evidence, not as
alternatives. All 682 local videos for the nine exercises were reprocessed from
`E:\archive\verified_data\verified_data`.

| Run | Gates | Good videos per exercise | Finding |
|---|---|---|---|
| `work/form_model_9_expanded/` | Strict `frontality 0.30–1.40` | curl 69, bench 44, deadlift 21, hammer 50, lat 31, pull up 43, push up 26, shoulder 27, squat 57 | Three exercises remain below 30 because of viewpoint and missing-feature gates. |
| `work/form_model_9_wide/` | Wide `frontality 0.05–1.60`, unrecorded frontality accepted; shoulder press uses a reduced feature set without trunk/shoulder columns | curl 86, bench 55, deadlift 31, hammer 58, lat 48, pull up 49, push up 57, shoulder 36, squat 72 | Every exercise reaches at least 30 videos, but detection gets worse: curl 9/16 and lat pulldown 9/15. More videos did not beat viewpoint quality. |

A later ablation widened the gate to `0.00` for squat, deadlift and push-up on
the expanded data. It helped only push-up (held-out false alarms 13/24 → 2/28,
detection 4/4) and cost squat (2/8 → 0/10) and deadlift (AUC 0.909 → 0.765), so
side views are accepted for push-up only. Full table:
`work/eval_metrics/view_gate_ablation.md`.

The exact video lists and train/held-out splits are in
`work/form_model_9_wide/VIDEO_COUNTS.md`. Shoulder press is the only exercise
using the reduced feature set, because Stage 2 could not record trunk lean or
shoulder swing for part of that pool; no values were imputed.

`exercise_reference.json` and `stage5_vlm_benchmark.py` contain a wider label
set for the separate 22-way VLM exercise-recognition benchmark. That benchmark
is not part of the nine-exercise form study.

## Honest limitations

Pooled not-measurable controls were flagged in **14/36** cases (~39%). This
camera/source floor is a measured limitation that bounds every detection
claim. Held-out good false alarms: lat pulldown 1/6 (AUC 0.848), curl 3/26
(AUC 0.941), push-up 2/28 (AUC 0.929), squat 2/23 (AUC 0.603). Hammer curl
(12/36) and shoulder press (9/16, with all 4 controls flagged) fail on held-out
good repetitions; the counts above carry that limitation.

**Detection is validated; attribution is not.** All 10 flagged lat-pulldown
trunk-lean faults were caught via flexion, extension, tempo or velocity; none
of the insufficient-lean reps had a correct-direction trunk feature among the
top three contributors. See `work/form_model_attribution/lat_pulldown/attribution.md`
and `work/feature_probe/FINDINGS.md`.

`Push up 4.mp4` is indexed under both pull up and push up in the Stage 1
markers, while `validation_manifest.csv` labels it only as a push-up fault.
That duplicated source affects the already-small pull-up/push-up evaluation
counts, so those two exercises are excluded from percentage claims until the
clip is relabelled and reprocessed.

## Weak-three strengthening

- Bench press has 0 measurable fault reps; detection stays undefined until
  faulty clips are labelled and scored.
- Hammer curl has 1 fault rep, 5 unlabelled reps, 0 controls and 12/36 held-good
  flags; the blank label and video-level flags must be resolved first.
- Shoulder press has all 15 fault reps from one video and all 4 controls
  flagged; control contamination and the `incomplete_extension` label must be
  reviewed first.
- `code/audit_last3.py` regenerates the read-only audit at
  `work/eval_metrics/last3_audit.md`.
- `work/eval_metrics/last3_label_guide.md` defines the human-adjudication
  protocol.
- `work/eval_metrics/last3_defense_brief.md` is the defense-ready summary and Q&A.
- `work/eval_metrics/last3_slide_insert.txt` is the exact slide insert prompt.
- No weights, thresholds, gate values, evaluation code or validator logic are
  changed by this remediation pass.

## Non-expert baseline comparison

`work/baseline_comparison/` compares the fitted Mahalanobis detector with
trivial bounds, an `Any-2SD` univariate rule fitted only on good training
reps, and the other two fitted detectors. On the validated lat-pulldown test
set, Mahalanobis gives **10/11** faults with **3/6** control flags and **1/6**
held-good flags; `Any-2SD` gives 8/11 with 6/6 control flags and 2/6 held-good
flags, and one-class SVM gives 11/11 but 6/6 control flags and 3/6 held-good
flags. The higher-detection alternatives therefore pay a clear false-positive
cost. This comparison uses no expert ratings.

## Level 2 metrics

`work/eval_metrics/level2.csv` and `level2.md` are computed from the saved
canonical scores only. Lat pulldown is **10/11** faults with **1/6** held-good
false alarms; curl is **8/11** faults. The file also reports per-movement
coverage and confusion counts for all nine exercises: push-up **4/4** faults
with **2/28** held-good false alarms, squat **2/8** with **2/23**, bench press
no faults with **1/16**, hammer curl **0/1** with **12/36**, shoulder press
**10/15** with **9/16**. No percentage is reported for deadlift or pull up.
These outputs are read-only with respect to `work/form_model`.

## Level 1 pose benchmark

`work/eval_metrics/level1.csv` uses Ultralytics pose metrics on COCO val2017
with the packaged `coco-pose.yaml` at `imgsz=640`. The mAP@0.5:0.95 values are
within 0.005 of the earlier benchmark: yolo11n-pose **0.503165** vs 0.502, and
yolo26n-pose **0.568940** vs 0.568. Precision, recall, mAP@0.5 and F1 are from
`metrics.pose`, not box metrics. No COCO train set was downloaded.

## Blind rating package

`work/rating_round_validated/` is the current package for the two raters. It
rebuilds the validated headline model exactly (max score difference `4e-15`),
so Level 4 ratings join to the same Level 2 outcomes as the reported lat
**10/11** and curl **8/11** results. The package contains 21 items: 16 TP, 4
FN and 1 TN; no FP item had a source video available. Feedback sources are 18
Qwen texts and 3 deterministic fallbacks. Two independent rater sheets were
returned; the binary verdict analysis is in
`work/eval_metrics/binary_verdict_analysis.md`.

`work/rating_round_wide/` rates the **wide secondary model** and is kept only as
a backup. It must not be sent to the raters: its ratings would join to a
different Level 2 outcome set from the validated headline result.

## Canonical run settings

`--good-root <project-root> --bad-root bad_run
--manifest data/recorded/validation_manifest.csv
--train-frac 0.8 --seed 42 --target-fpr 0.05
--min-conf 0.55 --min-frontality 0.30 --max-frontality 1.40
--view-gate per_exercise`

`per_exercise` keeps `0.30-1.40` for eight movements and accepts `0.00-1.40`
for push-up. Bad repetitions are evaluation-only. The old study-pool
`--min-reps 15` override is no longer needed because every movement now has
enough good repetitions after gating.

The historical `form_model_9_expanded` and `form_model_9_wide` runs used
strict and wide uniform gates respectively; they are evidence, not the shipped
setting.

## Live camera demo

The web app in `webapp/` includes a live screen at `/review/live`. The browser
captures JPEG frames and sends them over a WebSocket to the same FastAPI
service, which runs the packaged YOLO pose model and the validated repetition
tracker from `code/live_pipeline.py`. The browser only draws the returned 17
keypoints; no pose estimation or form model runs in the browser. Live frames
are processed in memory and are not written to disk.

Rep counts come from the validated tracker. A live rep gets a form verdict only
from the validated one-class detector, and is marked "not scored" when it fails
a quality gate; where no detector exists the page reports the count only. If the
pose stack or weights are missing, the page says the live service is unavailable
and shows no skeleton rather than a mock. The path was tested on CPU; a CUDA host
using `webapp/backend/requirements-live.txt` is recommended.

## Repository layout

- `code/` — pipeline and experiment scripts, technique reference JSON.
- `work/form_model/` — canonical expanded run, loaded by the live service.
- `work/eval_metrics/view_gate_ablation.md` — held-out evidence for the per-exercise viewpoint gate.
- `work/form_model_9/` — validated primary reports and scores for all nine exercises.
- `work/form_model_9_validated/` — local-only backup of that validated run.
- `work/form_model_9_expanded/` — strict-gate rerun on all 682 local videos.
- `work/form_model_9_wide/` — wide-gate rerun where every exercise has ≥30 videos.
- `work/form_model_attribution/` — direction-aware attribution analysis.
- `work/feature_probe/` — viewpoint-gating and feature-subset limitation probes.
- `work/live_sessions/` — text logs of the GPU Qwen2-VL demonstration.

Not included: raw recordings, extracted keypoints/metrics, model weights,
masked frames, archives and caches. These are excluded by `.gitignore` because
of size and privacy. Obtain YOLO weights through `ultralytics` and Qwen2-VL
through Hugging Face before running the pipeline.

## Running the scripts

Working Python stack: Python 3.13, NumPy, pandas, scikit-learn, SciPy, OpenCV,
Pillow, joblib, Ultralytics, Transformers, bitsandbytes, Accelerate, PyTorch
with CUDA, openpyxl and kagglehub. Qwen2-VL needs the CUDA environment; the
system Python is CPU-only.

Run from `code/` and use each script's `--help` for its arguments, for example:

```text
python stage1_pose_extraction.py --help
python stage2_angles_reps.py --help
python train_form_oneclass.py --help
python live_pipeline.py --help
python make_rating_items.py --help
```

## Future work

Closing the camera floor and attribution gaps requires same-camera,
same-performer and same-lighting good/bad recordings, more labelled faults per
direction, and a signed trunk-lean signal validated under those conditions.
