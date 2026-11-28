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

Mahalanobis model, threshold calibrated to flag 5% of training repetitions.

| Exercise | Good reps (train/held) | Fault reps | Detection | Control flags | Status |
|---|---:|---:|---:|---:|---|
| Barbell biceps curl | 96 / 26 | 11 | **8/11** | n/a | Headline, underpowered (p = 0.266, corrected p = 0.531) |
| Bench press | 15 / 3 | 0 | n/a | 5/10 | No faults to evaluate; study-only pool |
| Deadlift | 30 / 11 | 1 | 0/1 | 1/3 | Too few faults for a percentage claim |
| Hammer curl | 15 / 2 | 1 | 1/1 | n/a | One fault; study-only pool |
| Lat pulldown | 53 / 6 | 11 | **10/11** | 3/6 | Headline (p = 0.023, corrected p = 0.046) |
| Pull up | 164 / 46 | 1 | 1/1 | 6/12 | Too few faults for a percentage claim |
| Push up | 145 / 24 | 4 | 4/4 | n/a | Held-out FPR 54.2%, not usable |
| Shoulder press | 17 / 13 | 15 | 15/15 | 4/4 | FPR 53.8%, control flags 100%; confounded |
| Squat | 90 / 23 | 8 | 2/8 | n/a | Weak; study pool |

Only lat pulldown and barbell biceps curl have enough labelled faults for the
headline comparison. Six exercises use the full processed pool; bench press,
hammer curl and shoulder press use the smaller study-only metrics because the
full pool left them with 1, 8 and 10 reps after gates. Those three are reported
as low-sample and are not used for statistical claims.

## Expanded-video sensitivity runs

All 682 local videos for the nine exercises were reprocessed from
`E:\archive\verified_data\verified_data`, plus the study pool. These runs are
**secondary sensitivity analyses**; the validated headline above is unchanged.

| Run | Gates | Good videos per exercise | Finding |
|---|---|---|---|
| `work/form_model_9_expanded/` | Strict `frontality 0.30–1.40` | curl 69, bench 44, deadlift 21, hammer 50, lat 31, pull up 43, push up 26, shoulder 27, squat 57 | Three exercises remain below 30 because of viewpoint and missing-feature gates. |
| `work/form_model_9_wide/` | Wide `frontality 0.05–1.60`, unrecorded frontality accepted; shoulder press uses a reduced feature set without trunk/shoulder columns | curl 86, bench 55, deadlift 31, hammer 58, lat 48, pull up 49, push up 57, shoulder 36, squat 72 | Every exercise reaches at least 30 videos, but detection gets worse: curl 9/16 and lat pulldown 9/15. More videos did not beat viewpoint quality. |

The exact video lists and train/held-out splits are in
`work/form_model_9_wide/VIDEO_COUNTS.md`. Shoulder press is the only exercise
using the reduced feature set, because Stage 2 could not record trunk lean or
shoulder swing for part of that pool; no values were imputed.

`exercise_reference.json` and `stage5_vlm_benchmark.py` contain a wider label
set for the separate 22-way VLM exercise-recognition benchmark. That benchmark
is not part of the nine-exercise form study.

## Honest limitations

Pooled not-measurable controls were flagged in **10/21** cases (~48%). This
camera/source floor is a measured limitation that bounds every detection
claim. Held-out good FPR for lat pulldown is 16.7% (AUC 0.848); for curl it is
11.5% (AUC 0.941).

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
validated scores only. Lat pulldown is **10/11** faults with **1/6** held-good
false alarms; curl is **8/11** faults. No percentage is reported for deadlift
or pull up. These outputs are read-only with respect to `work/form_model`.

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
Qwen texts and 3 deterministic fallbacks. Two independent rater sheets are
ready; no rater scores have been analysed yet.

`work/rating_round_wide/` rates the **wide secondary model** and is kept only as
a backup. It must not be sent to the raters: its ratings would join to a
different Level 2 outcome set from the validated headline result.

## Validated run settings

`--good-root <project-root> --bad-root bad_run
--manifest data/recorded/validation_manifest.csv
--train-frac 0.8 --seed 42 --target-fpr 0.05
--min-conf 0.55 --min-frontality 0.30 --max-frontality 1.40`

For the three low-sample exercises the study metrics folder was used as the
good root with `--min-reps 15`. Bad repetitions are evaluation-only.

The expanded runs add `--min-frontality 0.05 --max-frontality 1.60
--allow-missing-frontality`; shoulder press in the wide run also uses
`--feature-set no_trunk`. Those flags are not part of the validated headline
setting.

## Repository layout

- `code/` — pipeline and experiment scripts, technique reference JSON.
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
