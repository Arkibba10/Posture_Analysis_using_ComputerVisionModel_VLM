# Form anomaly detection: lat_pulldown

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 31 (25 train, 6 held out), split 80:20 by video
- Good repetitions: 53 kept of 95
- Incorrect repetitions: 17 kept of 22 (11 measurable fault, 6 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 20
- good, viewpoint out of range: 22
- incorrect, viewpoint out of range: 5

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 15.4% | 100.0% | 100.0% | 0.0% | 0.986 |
| one_class_svm | 61.5% | 100.0% | 100.0% | 0.0% | 0.986 |
| isolation_forest | 0.0% | 18.2% | 50.0% | -31.8% | 0.8671 |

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
| unknown__lat_pulldown__lat_pulldown_3 | 1 | not_measurable | 31.824 | shoulder swing low (93.8, 24%); repetition duration low (1.5, 19%); peak joint speed high (341.0, 16%) |
| unknown__lat_pulldown__lat_pulldown_3 | 2 | not_measurable | 22.937 | repetition duration low (1.8, 29%); range of motion high (138.9, 21%); extension at the top high (173.9, 19%) |
| unknown__lat_pulldown__lat_pulldown_3 | 3 | not_measurable | 35.009 | repetition duration low (1.3, 36%); shoulder swing low (93.0, 23%); peak joint speed high (343.4, 19%) |
| unknown__lat_pulldown__lat_pulldown_4 | 1 | not_measurable | 39.905 | shoulder swing low (74.9, 45%); repetition duration low (1.3, 23%); range of motion low (46.0, 14%) |
| unknown__lat_pulldown__lat_pulldown_4 | 2 | not_measurable | 32.881 | shoulder swing low (73.0, 57%); repetition duration low (1.6, 21%); range of motion low (47.4, 10%) |
| unknown__lat_pulldown__lat_pulldown_4 | 3 | not_measurable | 65.017 | shoulder swing low (56.8, 65%); repetition duration low (1.7, 16%); trunk movement during the rep high (12.2, 7%) |
| unknown__lat_pulldown__lat_pulldown_5 | 1 | trunk_lean | 44.468 | extension at the top low (147.3, 40%); depth of flexion low (17.1, 18%); peak trunk lean low (4.0, 9%) |
| unknown__lat_pulldown__lat_pulldown_5 | 2 | trunk_lean | 197.170 | extension at the top low (105.4, 73%); shoulder swing low (73.9, 13%); depth of flexion low (24.6, 7%) |
| unknown__lat_pulldown__lat_pulldown_6 | 1 | trunk_lean | 121.666 | shoulder swing low (33.6, 65%); trunk movement during the rep high (17.9, 13%); depth of flexion high (139.3, 8%) |
| unknown__lat_pulldown__lat_pulldown_6 | 2 | trunk_lean | 29.945 | shoulder swing high (133.6, 26%); peak joint speed high (318.3, 19%); repetition duration low (1.3, 16%) |
| unknown__lat_pulldown__lat_pulldown_6 | 3 | trunk_lean | 21.076 | shoulder swing high (133.2, 45%); extension at the top high (174.8, 24%); up/down tempo balance low (0.2, 11%) |
| unknown__lat_pulldown__lat_pulldown_6 | 5 | trunk_lean | 14.506 | up/down tempo balance high (1.8, 20%); depth of flexion high (99.8, 19%); trunk movement during the rep low (0.9, 17%) |
| unknown__lat_pulldown__lat_pulldown_6 | 6 | trunk_lean | 19.496 | repetition duration low (1.2, 43%); trunk movement during the rep low (1.1, 15%); shoulder swing high (124.3, 14%) |
| unknown__lat_pulldown__lat_pulldown_6 | 7 | trunk_lean | 20.014 | repetition duration low (1.3, 31%); shoulder swing high (129.4, 27%); depth of flexion high (86.0, 15%) |
| unknown__lat_pulldown__lat_pulldown_6 | 8 | trunk_lean | 27.351 | repetition duration low (1.2, 24%); peak joint speed high (277.4, 21%); depth of flexion high (97.3, 19%) |
| unknown__lat_pulldown__lat_pulldown_6 | 9 | trunk_lean | 22.333 | repetition duration low (1.5, 42%); extension at the top high (174.3, 32%); depth of flexion high (95.9, 16%) |
| unknown__lat_pulldown__lat_pulldown_6 | 10 | trunk_lean | 35.565 | repetition duration low (1.2, 30%); depth of flexion high (115.7, 28%); extension at the top high (176.3, 26%) |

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