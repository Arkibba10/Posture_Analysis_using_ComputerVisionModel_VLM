# Form anomaly detection: barbell_biceps_curl

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 86 (69 train, 17 held out), split 80:20 by video
- Good repetitions: 153 kept of 173
- Incorrect repetitions: 17 kept of 25 (16 measurable fault, 1 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 19
- good, missing feature value: 1
- incorrect, viewpoint out of range: 4
- incorrect, missing feature value: 4

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 6.7% | 56.2% | 100.0% | -43.8% | 0.925 |
| one_class_svm | 20.0% | 100.0% | 100.0% | 0.0% | 0.9333 |
| isolation_forest | 3.3% | 62.5% | 100.0% | -37.5% | 0.9625 |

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
| unknown__barbell_biceps_curl__barbell_biceps_curl_1 | 1 | not_measurable | 39.102 | shoulder swing high (67.7, 56%); depth of flexion high (113.7, 34%); trunk movement during the rep high (12.2, 9%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_2 | 1 | body_wobble | 127.872 | trunk movement during the rep high (27.5, 74%); peak trunk lean high (32.3, 44%); up/down tempo balance high (2.1, 0%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_2 | 2 | body_wobble | 131.797 | trunk movement during the rep high (27.6, 74%); peak trunk lean high (32.3, 41%); repetition duration low (2.0, 2%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_2 | 3 | body_wobble | 52.406 | trunk movement during the rep high (19.8, 90%); shoulder swing high (47.1, 9%); average trunk lean high (11.4, 7%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_3 | 1 | trunk_lean | 52.801 | peak trunk lean high (22.0, 62%); trunk movement during the rep high (17.9, 34%); shoulder swing high (60.9, 28%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_5 | 2 | partial_rom | 35.705 | range of motion low (42.9, 33%); extension at the top low (116.7, 30%); depth of flexion high (73.8, 14%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_6 | 1 | partial_rom | 25.598 | range of motion low (45.0, 32%); extension at the top low (114.2, 31%); average trunk lean high (7.8, 19%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_6 | 2 | partial_rom | 31.289 | extension at the top low (103.6, 44%); average trunk lean high (10.1, 36%); range of motion low (39.9, 27%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_6 | 3 | partial_rom | 28.404 | extension at the top low (99.4, 63%); range of motion low (36.8, 33%); average trunk lean high (7.6, 12%) |
| unknown__barbell_biceps_curl__barbells_bicep_curl_4 | 1 | body_wobble | 30.166 | shoulder swing high (64.4, 90%); repetition duration low (1.3, 9%); depth of flexion high (62.9, 5%) |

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