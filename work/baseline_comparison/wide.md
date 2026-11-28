# Non-expert baseline comparison

No expert ratings are used. All baselines are evaluated on the same saved test repetitions. `Any-2SD` is fitted on good training reps only.

| Exercise | Method | Fault detection | Control flags | Held-good flags |
|---|---|---:|---:|---:|
| lat_pulldown | Mahalanobis (our detector) | 9/15 | 3/7 | 1/15 |
| lat_pulldown | Any-2SD rule | 8/15 | 3/7 | 1/15 |
| lat_pulldown | all_pass | 0/15 | 0/7 | 0/15 |
| lat_pulldown | all_flag | 15/15 | 7/7 | 15/15 |
| lat_pulldown | one_class_svm (saved) | 15/15 | 6/7 | 4/15 |
| lat_pulldown | isolation_forest (saved) | 5/15 | 3/7 | 0/15 |
| barbell_biceps_curl | Mahalanobis (our detector) | 9/16 | 1/1 | 2/30 |
| barbell_biceps_curl | Any-2SD rule | 15/16 | 1/1 | 5/30 |
| barbell_biceps_curl | all_pass | 0/16 | 0/1 | 0/30 |
| barbell_biceps_curl | all_flag | 16/16 | 1/1 | 30/30 |
| barbell_biceps_curl | one_class_svm (saved) | 16/16 | 1/1 | 6/30 |
| barbell_biceps_curl | isolation_forest (saved) | 10/16 | 1/1 | 1/30 |
