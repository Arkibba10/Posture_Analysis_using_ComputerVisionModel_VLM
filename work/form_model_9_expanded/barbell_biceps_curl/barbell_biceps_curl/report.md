# Form anomaly detection: barbell_biceps_curl

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 69 (55 train, 14 held out), split 80:20 by video
- Good repetitions: 123 kept of 173
- Incorrect repetitions: 11 kept of 25 (11 measurable fault, 0 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 19
- good, viewpoint out of range: 31
- incorrect, viewpoint out of range: 14

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 12.5% | 100.0% | n/a | n/a | 0.9432 |
| one_class_svm | 29.2% | 100.0% | n/a | n/a | 0.9583 |
| isolation_forest | 0.0% | 90.9% | n/a | n/a | 1.0 |

> No not-measurable control repetitions survived the quality gate for this exercise, so the camera/source confound cannot be estimated here. Treat bad detection as unadjusted.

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
| unknown__barbell_biceps_curl__barbell_biceps_curl_3 | 1 | trunk_lean | 79.764 | peak trunk lean high (22.0, 47%); shoulder swing high (60.9, 44%); trunk movement during the rep high (17.9, 36%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_5 | 1 | partial_rom | 48.097 | range of motion low (63.0, 33%); extension at the top low (141.7, 31%); depth of flexion high (78.6, 14%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_5 | 2 | partial_rom | 91.877 | extension at the top low (116.7, 55%); range of motion low (42.9, 28%); depth of flexion high (73.8, 5%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_5 | 3 | partial_rom | 69.024 | extension at the top low (126.8, 49%); range of motion low (51.4, 28%); trunk movement during the rep high (7.1, 18%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_5 | 4 | partial_rom | 24.181 | range of motion low (64.9, 51%); depth of flexion high (86.4, 40%); extension at the top low (151.3, 15%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_6 | 1 | partial_rom | 70.629 | extension at the top low (114.2, 65%); range of motion low (45.0, 26%); shoulder swing high (25.5, 6%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_6 | 2 | partial_rom | 86.917 | extension at the top low (103.6, 78%); range of motion low (39.9, 24%); repetition duration low (1.0, 3%) |
| unknown__barbell_biceps_curl__barbellcurl | 1 | shoulder_swing | 35.438 | shoulder swing high (33.5, 38%); peak trunk lean high (8.3, 15%); peak joint speed high (587.6, 12%) |
| unknown__barbell_biceps_curl__barbells_bicep_curl_4 | 1 | body_wobble | 81.465 | shoulder swing high (64.4, 93%); repetition duration low (1.3, 5%); extension at the top low (156.4, 3%) |
| unknown__barbell_biceps_curl__barbells_bicep_curl_4 | 2 | body_wobble | 48.662 | shoulder swing high (53.2, 91%); extension at the top low (156.1, 7%); repetition duration low (1.6, 6%) |
| unknown__barbell_biceps_curl__barbells_bicep_curl_4 | 3 | body_wobble | 37.942 | shoulder swing high (47.6, 87%); repetition duration low (1.4, 9%); extension at the top low (157.2, 7%) |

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