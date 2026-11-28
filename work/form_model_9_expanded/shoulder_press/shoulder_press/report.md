# Form anomaly detection: shoulder_press

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 27 (22 train, 5 held out), split 80:20 by video
- Good repetitions: 76 kept of 108
- Incorrect repetitions: 19 kept of 19 (15 measurable fault, 4 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 3
- good, viewpoint out of range: 29

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 0.0% | 40.0% | 50.0% | -10.0% | 0.9625 |
| one_class_svm | 31.2% | 100.0% | 75.0% | 25.0% | 0.9583 |
| isolation_forest | 0.0% | 13.3% | 0.0% | 13.3% | 0.9708 |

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
| unknown__shoulder_press__shoulder_press | 1 | not_measurable | 31.027 | shoulder swing high (154.5, 51%); trunk movement during the rep high (9.1, 34%); repetition duration high (3.9, 10%) |
| unknown__shoulder_press__shoulder_press | 2 | not_measurable | 27.873 | trunk movement during the rep high (10.0, 49%); shoulder swing high (148.7, 41%); extension at the top high (178.8, 4%) |
| unknown__shoulder_press__shoulder_press_2 | 4 | incomplete_extension | 38.348 | trunk movement during the rep high (14.4, 82%); extension at the top low (126.0, 8%); repetition duration low (1.2, 6%) |
| unknown__shoulder_press__shoulder_press_2 | 5 | incomplete_extension | 29.095 | shoulder swing low (42.9, 43%); trunk movement during the rep high (10.0, 39%); extension at the top low (113.6, 13%) |
| unknown__shoulder_press__shoulder_press_2 | 6 | incomplete_extension | 51.760 | trunk movement during the rep high (15.8, 77%); extension at the top low (108.0, 19%); range of motion low (66.2, 2%) |
| unknown__shoulder_press__shoulder_press_2 | 10 | incomplete_extension | 139.178 | trunk movement during the rep high (20.9, 55%); peak joint speed high (827.7, 28%); shoulder swing high (151.6, 15%) |
| unknown__shoulder_press__shoulder_press_2 | 11 | incomplete_extension | 76.675 | trunk movement during the rep high (17.6, 69%); peak joint speed high (624.8, 19%); shoulder swing high (132.9, 12%) |
| unknown__shoulder_press__shoulder_press_2 | 12 | incomplete_extension | 45.873 | peak joint speed high (715.4, 60%); shoulder swing high (128.4, 17%); trunk movement during the rep high (7.9, 12%) |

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