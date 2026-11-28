# Form anomaly detection: pull_up

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 27 (22 train, 5 held out), split 80:20 by video
- Good repetitions: 210 kept of 270
- Incorrect repetitions: 13 kept of 14 (1 measurable fault, 12 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 20
- good, viewpoint out of range: 40
- incorrect, viewpoint out of range: 1

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 19.6% | 100.0% | 50.0% | 50.0% | 1.0 |
| one_class_svm | 41.3% | 100.0% | 75.0% | 25.0% | 1.0 |
| isolation_forest | 15.2% | 100.0% | 50.0% | 50.0% | 1.0 |

### How to read these

**Held-out good FPR** is the only clean number. Those videos were never seen in fitting and come from the same source as the training data, so this is the model's genuine false alarm rate.

**Bad detection** is confounded upward. The incorrect clips differ from the training data in camera, performer and setting as well as in form, so part of any separation comes from those differences rather than from posture.

**Control flag rate** measures that confound directly. Those repetitions carry faults no metric in this feature set can detect, so on form alone they ought to pass. Whatever fraction is flagged is attributable to the change of source.

**Attributable margin** is detection minus control. It is a crude lower bound on what the model is catching because of posture. A margin near zero means the model is separating cameras, not form.

**AUC** is threshold free: the chance that a randomly chosen incorrect repetition scores higher than a randomly chosen good one. It carries the same confound as detection.

## Why repetitions were flagged

The Mahalanobis distance decomposes exactly across features, so each flag names the measurements responsible. This is what the vision language model receives as context.

| Video | Rep | Labelled fault | Score | Main contributors |
|---|---:|---|---:|---|
| unknown__pull_up__pull_up_2 | 3 | not_measurable | 23.138 | depth of flexion high (108.3, 42%); range of motion low (53.8, 21%); shoulder swing high (137.0, 20%) |
| unknown__pull_up__pull_up_2 | 4 | not_measurable | 41.092 | depth of flexion high (143.6, 33%); repetition duration high (5.1, 32%); range of motion low (25.7, 16%) |
| unknown__pull_up__pull_up_2 | 5 | not_measurable | 150.844 | trunk movement during the rep high (45.9, 92%); peak trunk lean high (49.3, 15%); range of motion low (59.8, 2%) |
| unknown__pull_up__pull_up_2 | 6 | not_measurable | 140.498 | trunk movement during the rep high (42.9, 86%); up/down tempo balance high (7.4, 15%); peak trunk lean high (47.0, 4%) |
| unknown__pull_up__pull_up_3 | 1 | not_measurable | 94.020 | peak trunk lean high (44.3, 58%); trunk movement during the rep high (31.3, 32%); average trunk lean low (7.0, 5%) |
| unknown__pull_up__pull_up_3 | 7 | not_measurable | 39.461 | depth of flexion high (144.5, 56%); range of motion low (28.4, 24%); shoulder swing high (142.4, 17%) |
| unknown__pull_up__push_up_4 | 1 | partial_rom | 321.493 | peak trunk lean high (122.6, 64%); average trunk lean high (100.2, 47%); repetition duration high (4.3, 4%) |

## Limitation

Correct and incorrect examples come from different sources. The one-class design keeps that out of the fitting, but it cannot be removed from the evaluation. A held-out set of incorrect repetitions filmed under the same conditions as the training data would close the gap; until then the attributable margin is the honest figure to quote.

## Features used

- `rom_deg` — range of motion
- `peak_flexion_deg` — depth of flexion
- `peak_extension_deg` — extension at the top
- `trunk_lean_mean_deg` — average trunk lean
- `trunk_lean_max_deg` — peak trunk lean
- `trunk_lean_range_deg` — trunk movement during the rep
- `shoulder_swing_range_deg` — shoulder swing
- `duration_s` — repetition duration
- `tempo_ratio` — up/down tempo balance
- `peak_velocity_dps` — peak joint speed

All of these are angles, durations or ratios. None carries absolute image scale, so none can encode camera distance or frame size directly.