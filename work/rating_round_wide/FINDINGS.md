# Blind rating round — archive-based wide model

This is a **secondary evaluation** of `work/form_model_9_wide`, not of the
validated headline model. The wide model was chosen because all of its source
videos are present locally; the validated model's held-out good clips for the
false-positive/true-negative groups are missing.

## Setup

- Good pool: `E:\G12\G12\good_all` (682 reprocessed videos plus study pool).
- Fault/control pool: `E:\G12\G12\bad_run`, labels from
  `data\recorded\validation_manifest.csv`.
- Model: Mahalanobis, fitted on good reps only, video-level 80:20 split,
  seed 42, 5% training FPR.
- Gates: keypoint confidence >= 0.55, frontality 0.05–1.60, unrecorded
  frontality accepted. Exercises: lat pulldown, barbell biceps curl.
- The rebuild matched the saved `rep_scores.csv`: 30 lat test reps
  (max score difference 4e-15) and 46 curl test reps (7e-15).

## Sample

All 76 test reps had a source video on this machine (1,615 videos indexed
under `E:\archive\verified_data\verified_data` and
`E:\G12\G12\data\recorded\incorrect`). The stratified sample contains **37
items**:

| Exercise | TP | FN | TN | FP | Total |
|---|---:|---:|---:|---:|---:|
| lat_pulldown | 8 | 2 | 7 | 1 | 18 |
| barbell_biceps_curl | 8 | 2 | 7 | 2 | 19 |
| **Total** | **16** | **4** | **14** | **3** | **37** |

TP = fault flagged, FN = fault missed, TN = good rep passed, FP = good rep
flagged.

## Generation

- All **37/37** items were generated with `--vlm qwen` in the GPU venv.
- **31/37** feedback texts came from Qwen2-VL after validation.
- **6/37** used the deterministic rule-based fallback because the validator
  rejected contradictory model text (`CONTRADICTION`, usually an ROM verdict
  opposite to the supplied measurement context). The fallback is part of the
  live pipeline, not a generation failure.
- Live scoring differed from the rebuilt score on no item.

## Files for the raters

Send only `rating_sheet_rater_A.xlsx`, `rating_sheet_rater_B.xlsx` and the
`media/` folder. Each sheet embeds a three-frame strip per item and has
drop-down fields for fault presence and four 1–5 dimensions: D1 relevance,
D2 correctness, D3 consequences, D4 grounding.

Keep private: `rating_key.csv`, `sample_plan.csv`, `rating_items.csv`,
`model_inputs/`, `cache/`, `prompt_used.txt`. Ratings should be analysed only
after both raters finish and their sheets are locked.
