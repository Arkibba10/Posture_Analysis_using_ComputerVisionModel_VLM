# Level 2 metrics

Read from the saved validated `work/form_model/<exercise>/rep_scores.csv` 
files. Nothing under `work/form_model` was written to.

TP/FN are from faulty test repetitions (`set == bad_fault`); 
FP/TN are from held-out good repetitions (`set == good_heldout`). 
Counts are shown next to every rate. Precision and recall have 95% 
Wilson intervals. F1 intervals are Wilson-style intervals on 
`2TP/(2TP+FP+FN)`; macro F1 has no single binomial denominator.

This is the canonical expanded run. Every scored stage-2 clip is used,
and the viewpoint gate accepts side views for push-up only. Bench
press, hammer curl and shoulder press became measurable for the first
time when their missing clips were scored.

## Coverage

| Exercise | Good videos | Good reps (train / held) | Fault reps | Control reps | Unlabelled |
|---|---:|---:|---:|---:|---:|
| lat_pulldown | 28 | 59 (53 / 6) | 11 | 6 | 0 |
| barbell_biceps_curl | 52 | 122 (96 / 26) | 11 | 0 | 0 |
| deadlift | 10 | 41 (30 / 11) | 1 | 3 | 3 |
| pull_up | 27 | 210 (164 / 46) | 1 | 12 | 0 |
| push_up | 48 | 295 (267 / 28) | 4 | 1 | 0 |
| squat | 23 | 113 (90 / 23) | 8 | 0 | 0 |
| bench_press | 39 | 82 (66 / 16) | 0 | 10 | 0 |
| hammer_curl | 40 | 130 (94 / 36) | 1 | 0 | 5 |
| shoulder_press | 27 | 99 (83 / 16) | 15 | 4 | 0 |

## Headline exercises

| Exercise | TP | FN | FP | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---|---|---|
| lat_pulldown | 10 | 1 | 1 | 5 | 10/11 = 0.909 [95% Wilson 0.623, 0.984] | 10/11 = 0.909 [95% Wilson 0.623, 0.984] | 20/22 = 0.909 [95% Wilson-style 0.722, 0.975] |
| barbell_biceps_curl | 8 | 3 | 3 | 23 | 8/11 = 0.727 [95% Wilson 0.434, 0.903] | 8/11 = 0.727 [95% Wilson 0.434, 0.903] | 16/22 = 0.727 [95% Wilson-style 0.518, 0.868] |

## Pooled and macro summaries

- Pooled counts: TP 18, FN 4, FP 4, TN 28.
- Micro precision: 18/22 = 0.818 [95% Wilson 0.615, 0.927].
- Micro recall: 18/22 = 0.818 [95% Wilson 0.615, 0.927].
- Micro F1: 36/44 = 0.818 [95% Wilson-style 0.680, 0.905].
- Macro F1: mean of 0.909 (lat) and 0.727 (curl) = **0.818** (point only; no Wilson interval).

## Counts only: exercises not used for the headline rates

No rate or percentage is reported for these exercises. Bench press has
no labelled fault repetitions, so detection is undefined; its control
flags are the only evidence. Hammer curl and shoulder press are now
measured on enough held-out good repetitions to show they fail as
general-purpose detectors, and the app marks them experimental.

| Exercise | TP | FN | FP | TN | Control flagged |
|---|---:|---:|---:|---:|---:|
| deadlift | 0 | 1 | 1 | 10 | 1/3 |
| pull_up | 1 | 0 | 9 | 37 | 6/12 |
| push_up | 4 | 0 | 2 | 26 | 0/1 |
| squat | 2 | 6 | 2 | 21 | 0/0 |
| bench_press | 0 | 0 | 1 | 15 | 0/10 |
| hammer_curl | 0 | 1 | 12 | 24 | 0/0 |
| shoulder_press | 10 | 5 | 9 | 7 | 4/4 |
