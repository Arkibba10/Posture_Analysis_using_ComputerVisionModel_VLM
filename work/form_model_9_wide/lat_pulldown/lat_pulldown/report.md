# Form anomaly detection: lat_pulldown

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 48 (38 train, 10 held out), split 80:20 by video
- Good repetitions: 75 kept of 95
- Incorrect repetitions: 22 kept of 22 (15 measurable fault, 7 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 20

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 6.7% | 60.0% | 42.9% | 17.1% | 0.9511 |
| one_class_svm | 26.7% | 100.0% | 85.7% | 14.3% | 0.9867 |
| isolation_forest | 0.0% | 33.3% | 42.9% | -9.5% | 0.8667 |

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
| unknown__lat_pulldown__lat_pulldown_1 | 1 | trunk_lean | 86.066 | trunk movement during the rep high (46.9, 56%); peak trunk lean high (59.5, 20%); repetition duration low (0.8, 15%) |
| unknown__lat_pulldown__lat_pulldown_1 | 2 | trunk_lean | 58.342 | trunk movement during the rep high (42.4, 65%); peak trunk lean high (60.3, 21%); repetition duration low (2.1, 7%) |
| unknown__lat_pulldown__lat_pulldown_1 | 3 | trunk_lean | 40.877 | trunk movement during the rep high (30.1, 31%); average trunk lean high (44.2, 22%); repetition duration low (1.3, 20%) |
| unknown__lat_pulldown__lat_pulldown_4 | 1 | not_measurable | 17.286 | repetition duration low (1.3, 37%); depth of flexion high (109.4, 26%); range of motion low (46.0, 25%) |
| unknown__lat_pulldown__lat_pulldown_4 | 2 | not_measurable | 17.190 | repetition duration low (1.6, 31%); shoulder swing low (73.0, 25%); range of motion low (47.4, 22%) |
| unknown__lat_pulldown__lat_pulldown_4 | 3 | not_measurable | 28.100 | shoulder swing low (56.8, 30%); repetition duration low (1.7, 21%); depth of flexion high (118.5, 21%) |
| unknown__lat_pulldown__lat_pulldown_5 | 1 | trunk_lean | 25.469 | extension at the top low (147.3, 40%); depth of flexion low (17.1, 19%); peak trunk lean low (4.0, 15%) |
| unknown__lat_pulldown__lat_pulldown_5 | 2 | trunk_lean | 111.716 | extension at the top low (105.4, 80%); peak trunk lean low (3.5, 5%); depth of flexion low (24.6, 5%) |
| unknown__lat_pulldown__lat_pulldown_6 | 1 | trunk_lean | 58.056 | shoulder swing low (33.6, 29%); depth of flexion high (139.3, 24%); range of motion low (29.2, 15%) |
| unknown__lat_pulldown__lat_pulldown_6 | 2 | trunk_lean | 16.779 | repetition duration low (1.3, 29%); trunk movement during the rep low (0.9, 18%); extension at the top high (170.1, 16%) |
| unknown__lat_pulldown__lat_pulldown_6 | 9 | trunk_lean | 16.840 | repetition duration low (1.5, 33%); extension at the top high (174.3, 31%); depth of flexion high (95.9, 27%) |
| unknown__lat_pulldown__lat_pulldown_6 | 10 | trunk_lean | 27.789 | depth of flexion high (115.7, 34%); repetition duration low (1.2, 28%); extension at the top high (176.3, 27%) |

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