# Form anomaly detection: shoulder_press

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 27 (22 train, 5 held out), split 80:20 by video
- Good repetitions: 99 kept of 136
- Incorrect repetitions: 19 kept of 19 (15 measurable fault, 4 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 2
- good, viewpoint out of range: 35

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 56.2% | 66.7% | 100.0% | -33.3% | 0.6125 |
| one_class_svm | 62.5% | 93.3% | 100.0% | -6.7% | 0.6667 |
| isolation_forest | 50.0% | 53.3% | 75.0% | -21.7% | 0.5792 |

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
| unknown__shoulder_press__shoulder_press | 1 | not_measurable | 33.759 | shoulder swing high (154.5, 51%); trunk movement during the rep high (9.1, 42%); repetition duration high (3.9, 5%) |
| unknown__shoulder_press__shoulder_press | 2 | not_measurable | 38.959 | trunk movement during the rep high (10.0, 57%); shoulder swing high (148.7, 36%); extension at the top high (178.8, 2%) |
| unknown__shoulder_press__shoulder_press_2 | 1 | incomplete_extension | 32.685 | peak joint speed high (634.7, 112%); shoulder swing high (137.8, 10%); up/down tempo balance low (1.1, 1%) |
| unknown__shoulder_press__shoulder_press_2 | 2 | incomplete_extension | 28.676 | peak joint speed high (573.2, 104%); average trunk lean high (23.1, 6%); up/down tempo balance low (0.7, 4%) |
| unknown__shoulder_press__shoulder_press_2 | 3 | incomplete_extension | 21.840 | trunk movement during the rep high (7.8, 54%); peak joint speed high (386.0, 16%); repetition duration low (1.1, 16%) |
| unknown__shoulder_press__shoulder_press_2 | 4 | incomplete_extension | 74.862 | trunk movement during the rep high (14.4, 92%); repetition duration low (1.2, 8%); shoulder swing low (82.9, 2%) |
| unknown__shoulder_press__shoulder_press_2 | 5 | incomplete_extension | 42.080 | trunk movement during the rep high (10.0, 66%); shoulder swing low (42.9, 37%); repetition duration low (1.2, 8%) |
| unknown__shoulder_press__shoulder_press_2 | 6 | incomplete_extension | 90.022 | trunk movement during the rep high (15.8, 94%); repetition duration low (1.3, 4%); shoulder swing low (86.0, 1%) |
| unknown__shoulder_press__shoulder_press_2 | 9 | incomplete_extension | 16.105 | trunk movement during the rep high (7.4, 55%); repetition duration low (1.3, 22%); depth of flexion low (22.8, 14%) |
| unknown__shoulder_press__shoulder_press_2 | 10 | incomplete_extension | 252.058 | trunk movement during the rep high (20.9, 63%); peak joint speed high (827.7, 35%); up/down tempo balance high (2.8, 2%) |
| unknown__shoulder_press__shoulder_press_2 | 11 | incomplete_extension | 140.331 | trunk movement during the rep high (17.6, 76%); peak joint speed high (624.8, 25%); up/down tempo balance high (2.9, 4%) |
| unknown__shoulder_press__shoulder_press_2 | 12 | incomplete_extension | 77.148 | peak joint speed high (715.4, 85%); trunk movement during the rep high (7.9, 11%); shoulder swing high (128.4, 4%) |
| unknown__shoulder_press__shoulderpress | 1 | not_measurable | 16.127 | up/down tempo balance high (3.7, 59%); trunk movement during the rep high (5.9, 28%); repetition duration low (2.0, 7%) |
| unknown__shoulder_press__shoulderpress | 2 | not_measurable | 47.409 | trunk movement during the rep high (11.2, 69%); peak joint speed high (483.6, 34%); average trunk lean high (14.0, 1%) |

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