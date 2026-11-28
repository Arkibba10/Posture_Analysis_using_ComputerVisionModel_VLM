# Form anomaly detection: hammer_curl

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 9 (7 train, 2 held out), split 80:20 by video
- Good repetitions: 17 kept of 29
- Incorrect repetitions: 6 kept of 15 (1 measurable fault, 0 not-measurable control, 5 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 4
- good, viewpoint out of range: 8
- incorrect, keypoint confidence < 0.55: 1
- incorrect, viewpoint out of range: 8

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 100.0% | 100.0% | n/a | n/a | 1.0 |
| one_class_svm | 100.0% | 100.0% | n/a | n/a | 1.0 |
| isolation_forest | 0.0% | 0.0% | n/a | n/a | 0.5 |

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
| unknown__hammer_curl__hammer_curl_3 | 3 | nan | 32.636 | trunk movement during the rep high (8.3, 28%); shoulder swing high (22.8, 26%); repetition duration low (1.7, 23%) |
| unknown__hammer_curl__hammer_curl_3 | 4 | nan | 66.762 | shoulder swing high (40.5, 71%); repetition duration low (1.4, 16%); average trunk lean high (4.7, 5%) |
| unknown__hammer_curl__hammer_curl_3 | 5 | nan | 35.876 | shoulder swing high (25.9, 36%); repetition duration low (1.3, 29%); trunk movement during the rep high (7.9, 18%) |
| unknown__hammer_curl__hammer_curl_3 | 6 | nan | 59.126 | shoulder swing high (32.8, 43%); trunk movement during the rep high (10.5, 28%); repetition duration low (1.8, 12%) |
| unknown__hammer_curl__hammer_curl_3 | 7 | nan | 52.536 | repetition duration low (1.1, 26%); shoulder swing high (24.0, 23%); average trunk lean high (7.7, 22%) |
| unknown__hammer_curl__hammercurl | 1 | shoulder_swing | 63.907 | shoulder swing high (46.0, 87%); trunk movement during the rep high (7.4, 3%); extension at the top high (180.0, 3%) |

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