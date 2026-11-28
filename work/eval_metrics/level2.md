# Level 2 metrics

Read from the saved validated `work/form_model/<exercise>/rep_scores.csv` 
files. Nothing under `work/form_model` was written to.

TP/FN are from faulty test repetitions (`set == bad_fault`); 
FP/TN are from held-out good repetitions (`set == good_heldout`). 
Counts are shown next to every rate. Precision and recall have 95% 
Wilson intervals. F1 intervals are Wilson-style intervals on 
`2TP/(2TP+FP+FN)`; macro F1 has no single binomial denominator.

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

No rate or percentage is reported for these exercises.

| Exercise | TP | FN | FP | TN |
|---|---:|---:|---:|---:|
| deadlift | 0 | 1 | 1 | 10 |
| pull_up | 1 | 0 | 9 | 37 |
