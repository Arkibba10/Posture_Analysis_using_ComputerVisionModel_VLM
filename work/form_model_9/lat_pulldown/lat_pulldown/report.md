# Form anomaly detection: lat_pulldown

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 28 (22 train, 6 held out), split 80:20 by video
- Good repetitions: 59 kept of 117
- Incorrect repetitions: 17 kept of 22 (11 measurable fault, 6 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 26
- good, viewpoint out of range: 32
- incorrect, viewpoint out of range: 5

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 16.7% | 90.9% | 50.0% | 40.9% | 0.8485 |
| one_class_svm | 50.0% | 100.0% | 100.0% | 0.0% | 0.8333 |
| isolation_forest | 33.3% | 9.1% | 16.7% | -7.6% | 0.5303 |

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
| unknown__lat_pulldown__lat_pulldown_4 | 1 | not_measurable | 39.421 | depth of flexion high (109.4, 36%); range of motion low (46.0, 21%); peak joint speed high (253.6, 14%) |
| unknown__lat_pulldown__lat_pulldown_4 | 2 | not_measurable | 26.249 | depth of flexion high (106.1, 38%); range of motion low (47.4, 23%); repetition duration low (1.6, 22%) |
| unknown__lat_pulldown__lat_pulldown_4 | 3 | not_measurable | 47.108 | depth of flexion high (118.5, 33%); shoulder swing low (56.8, 19%); repetition duration low (1.7, 19%) |
| unknown__lat_pulldown__lat_pulldown_5 | 1 | trunk_lean | 28.181 | depth of flexion low (17.1, 31%); extension at the top low (147.3, 22%); peak joint speed high (292.0, 21%) |
| unknown__lat_pulldown__lat_pulldown_5 | 2 | trunk_lean | 53.662 | extension at the top low (105.4, 80%); depth of flexion low (24.6, 15%); peak joint speed high (249.0, 7%) |
| unknown__lat_pulldown__lat_pulldown_6 | 1 | trunk_lean | 95.880 | depth of flexion high (139.3, 27%); trunk movement during the rep high (17.9, 21%); shoulder swing low (33.6, 19%) |
| unknown__lat_pulldown__lat_pulldown_6 | 2 | trunk_lean | 30.073 | peak joint speed high (318.3, 17%); shoulder swing high (133.6, 16%); up/down tempo balance high (1.8, 15%) |
| unknown__lat_pulldown__lat_pulldown_6 | 5 | trunk_lean | 27.965 | depth of flexion high (99.8, 25%); average trunk lean high (17.5, 19%); up/down tempo balance high (1.8, 15%) |
| unknown__lat_pulldown__lat_pulldown_6 | 6 | trunk_lean | 21.513 | repetition duration low (1.2, 39%); shoulder swing high (124.3, 13%); depth of flexion high (79.0, 12%) |
| unknown__lat_pulldown__lat_pulldown_6 | 7 | trunk_lean | 26.151 | repetition duration low (1.3, 41%); depth of flexion high (86.0, 20%); shoulder swing high (129.4, 17%) |
| unknown__lat_pulldown__lat_pulldown_6 | 8 | trunk_lean | 29.902 | depth of flexion high (97.3, 32%); repetition duration low (1.2, 27%); peak joint speed high (277.4, 14%) |
| unknown__lat_pulldown__lat_pulldown_6 | 9 | trunk_lean | 26.043 | repetition duration low (1.5, 34%); depth of flexion high (95.9, 31%); extension at the top high (174.3, 20%) |
| unknown__lat_pulldown__lat_pulldown_6 | 10 | trunk_lean | 44.929 | depth of flexion high (115.7, 42%); repetition duration low (1.2, 26%); range of motion low (60.6, 13%) |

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