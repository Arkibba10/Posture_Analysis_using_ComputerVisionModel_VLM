# Form anomaly detection: pull_up

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 43 (34 train, 9 held out), split 80:20 by video
- Good repetitions: 148 kept of 207
- Incorrect repetitions: 13 kept of 14 (1 measurable fault, 12 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 19
- good, viewpoint out of range: 40
- incorrect, viewpoint out of range: 1

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 8.0% | 100.0% | 50.0% | 50.0% | 0.96 |
| one_class_svm | 44.0% | 100.0% | 75.0% | 25.0% | 1.0 |
| isolation_forest | 8.0% | 100.0% | 50.0% | 50.0% | 1.0 |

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
| unknown__pull_up__pull_up_2 | 3 | not_measurable | 23.854 | depth of flexion high (108.3, 36%); range of motion low (53.8, 25%); shoulder swing high (137.0, 21%) |
| unknown__pull_up__pull_up_2 | 4 | not_measurable | 51.280 | repetition duration high (5.1, 52%); depth of flexion high (143.6, 19%); range of motion low (25.7, 15%) |
| unknown__pull_up__pull_up_2 | 5 | not_measurable | 112.449 | trunk movement during the rep high (45.9, 68%); peak trunk lean high (49.3, 38%); up/down tempo balance high (2.9, 5%) |
| unknown__pull_up__pull_up_2 | 6 | not_measurable | 186.901 | up/down tempo balance high (7.4, 54%); trunk movement during the rep high (42.9, 36%); peak trunk lean high (47.0, 12%) |
| unknown__pull_up__pull_up_3 | 1 | not_measurable | 105.929 | peak trunk lean high (44.3, 63%); up/down tempo balance high (4.3, 24%); repetition duration high (4.1, 5%) |
| unknown__pull_up__pull_up_3 | 7 | not_measurable | 42.054 | depth of flexion high (144.5, 45%); range of motion low (28.4, 28%); shoulder swing high (142.4, 16%) |
| unknown__pull_up__push_up_4 | 1 | partial_rom | 323.142 | peak trunk lean high (122.6, 59%); average trunk lean high (100.2, 40%); repetition duration high (4.3, 6%) |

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