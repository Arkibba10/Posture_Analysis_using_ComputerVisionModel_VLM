# G12 — Posture Analysis using Computer Vision Model & VLM

End-to-end form-feedback system for gym exercises. The project combines
pretrained perception and language models with a small one-class anomaly
detector fitted **only on correct-form repetitions**.

## What the system does

1. **Pose estimation** — a pretrained YOLO pose model extracts keypoints from
   each video frame.
2. **Metric extraction** — angles, range of motion, trunk lean, shoulder
   swing, duration, tempo and peak velocity are computed per repetition.
3. **One-class detection** — Mahalanobis distance, one-class SVM and isolation
   forest are fitted on good repetitions only; incorrect repetitions are used
   exclusively for evaluation. A 80:20 split by video prevents near-duplicate
   leakage.
4. **Feedback** — a masked frame plus numeric detector context is sent to
   Qwen2-VL, and the reply is checked by a rule-based validator with a
   deterministic fallback.
5. **Blind rating protocol** — a stratified sample of flagged/missed/passed
   repetitions is packaged for two independent raters.

The scientific contribution is the integration, downstream model selection on
project-specific data, good-only fitting, and bounded evaluation that
separates **detection** from **attribution**. No foundation model was trained
from scratch.

## Headline results

| Exercise | Detection | Control flags | Held-out good FPR | AUC | Statistical result |
|---|---:|---:|---:|---:|---|
| Lat pulldown | **10/11** | 3/6 | 16.7% | 0.848 | Fisher p = 0.023, Bonferroni p = 0.046 |
| Barbell biceps curl | **8/11** | n/a | 11.5% | 0.941 | Fisher p = 0.266, Bonferroni p = 0.531 (underpowered) |

Pooled not-measurable controls were flagged in **10/21** cases (~48%). This
camera/source floor is a measured limitation: it bounds every detection claim.
Pull-up and deadlift have too few labelled faults for percentages.

**Detection is validated; attribution is not.** All 10 flagged lat-pulldown
trunk-lean faults were caught via flexion, extension, tempo or velocity; none
of the insufficient-lean reps had a correct-direction trunk feature among the
top three contributors. See `work/form_model_attribution/lat_pulldown/attribution.md`
and `work/feature_probe/FINDINGS.md`.

## Validated run settings

`--good-root <project-root> --bad-root bad_run
--manifest data/recorded/validation_manifest.csv
--train-frac 0.8 --seed 42 --target-fpr 0.05
--min-conf 0.55 --min-frontality 0.30 --max-frontality 1.40`

After gates: curl 52 good videos / 122 reps; lat pulldown 28 good videos /
59 reps. Bad reps are evaluation-only. See `work/form_model/*/report.md`.

## Repository layout

- `code/` — pipeline and experiment scripts, technique reference JSON.
- `work/form_model/` — validated reports, per-exercise results and scores.
- `work/form_model_attribution/` — direction-aware attribution analysis.
- `work/feature_probe/` — viewpoint-gating and feature-subset limitation probes.
- `work/live_sessions/` — text logs of the GPU Qwen2-VL demonstration.

Not included: raw recordings, extracted keypoints/metrics, model weights,
masked frames, and archives. These are excluded by `.gitignore` because of
size and privacy. Obtain YOLO weights through `ultralytics` and Qwen2-VL
through Hugging Face before running the pipeline.

## Running the scripts

Working Python stack used in validation: Python 3.13, NumPy, pandas,
scikit-learn, SciPy, OpenCV, Pillow, joblib, Ultralytics, Transformers,
bitsandbytes, Accelerate, PyTorch with CUDA, openpyxl and kagglehub. Qwen2-VL
needs the CUDA environment; the system Python is CPU-only.

Run from `code/` and use each script's `--help` for its arguments, for example:

```text
python stage1_pose_extraction.py --help
python stage2_angles_reps.py --help
python train_form_oneclass.py --help
python live_pipeline.py --help
python make_rating_items.py --help
```

`make_rating_items.py` rebuilds the validated model and refuses to draw a
rating sample unless its scores match the saved `rep_scores.csv`.

## Future work

Closing the camera floor and attribution gaps requires same-camera,
same-performer and same-lighting good/bad recordings, more labelled faults per
direction, and a signed trunk-lean signal validated under those conditions.
