# Non-expert baseline comparison

No expert ratings are used. All baselines are evaluated on the same saved test repetitions. `Any-2SD` is fitted on good training reps only.

| Exercise | Method | Fault detection | Control flags | Held-good flags |
|---|---|---:|---:|---:|
| lat_pulldown | Mahalanobis (our detector) | 10/11 | 3/6 | 1/6 |
| lat_pulldown | Any-2SD rule | 8/11 | 6/6 | 2/6 |
| lat_pulldown | all_pass | 0/11 | 0/6 | 0/6 |
| lat_pulldown | all_flag | 11/11 | 6/6 | 6/6 |
| lat_pulldown | one_class_svm (saved) | 11/11 | 6/6 | 3/6 |
| lat_pulldown | isolation_forest (saved) | 1/11 | 1/6 | 2/6 |
| barbell_biceps_curl | Mahalanobis (our detector) | 8/11 | n/a | 3/26 |
| barbell_biceps_curl | Any-2SD rule | 11/11 | n/a | 6/26 |
| barbell_biceps_curl | all_pass | 0/11 | n/a | 0/26 |
| barbell_biceps_curl | all_flag | 11/11 | n/a | 26/26 |
| barbell_biceps_curl | one_class_svm (saved) | 11/11 | n/a | 9/26 |
| barbell_biceps_curl | isolation_forest (saved) | 6/11 | n/a | 0/26 |
