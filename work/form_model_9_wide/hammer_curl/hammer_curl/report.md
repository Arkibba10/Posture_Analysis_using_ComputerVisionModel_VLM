# Form anomaly detection: hammer_curl

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 58 (46 train, 12 held out), split 80:20 by video
- Good repetitions: 137 kept of 159
- Incorrect repetitions: 13 kept of 15 (3 measurable fault, 3 not-measurable control, 7 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 10
- good, range of motion under 20 deg: 3
- good, missing feature value: 9
- incorrect, keypoint confidence < 0.55: 1
- incorrect, viewpoint out of range: 1

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 20.0% | 100.0% | 100.0% | 0.0% | 0.9111 |
| one_class_svm | 33.3% | 100.0% | 100.0% | 0.0% | 0.9167 |
| isolation_forest | 10.0% | 66.7% | 100.0% | -33.3% | 0.9444 |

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
| unknown__hammer_curl__hammer_curl | 1 | not_measurable | 210.652 | shoulder swing high (107.7, 88%); up/down tempo balance high (3.6, 7%); repetition duration low (1.5, 2%) |
| unknown__hammer_curl__hammer_curl | 2 | not_measurable | 257.511 | shoulder swing high (113.8, 84%); extension at the top low (130.6, 11%); average trunk lean high (10.4, 3%) |
| unknown__hammer_curl__hammer_curl | 3 | not_measurable | 277.349 | shoulder swing high (107.9, 72%); extension at the top low (113.6, 19%); up/down tempo balance high (4.0, 6%) |
| unknown__hammer_curl__hammer_curl2 | 3 | shoulder_swing | 263.364 | trunk movement during the rep high (63.0, 52%); shoulder swing high (79.6, 24%); average trunk lean high (26.9, 22%) |
| unknown__hammer_curl__hammer_curl2 | 4 | shoulder_swing | 493.288 | shoulder swing high (130.6, 46%); average trunk lean high (37.6, 33%); trunk movement during the rep high (67.7, 27%) |
| unknown__hammer_curl__hammer_curl_3 | 2 | nan | 24.084 | shoulder swing high (39.6, 54%); trunk movement during the rep high (18.9, 37%); repetition duration low (1.8, 7%) |
| unknown__hammer_curl__hammercurl | 1 | shoulder_swing | 25.190 | shoulder swing high (46.0, 84%); repetition duration high (4.5, 7%); peak joint speed high (507.9, 5%) |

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