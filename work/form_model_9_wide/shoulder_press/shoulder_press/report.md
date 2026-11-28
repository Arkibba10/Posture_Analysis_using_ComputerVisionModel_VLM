# Form anomaly detection: shoulder_press

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 36 (29 train, 7 held out), split 80:20 by video
- Good repetitions: 105 kept of 108
- Incorrect repetitions: 19 kept of 19 (15 measurable fault, 4 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 3

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 25.0% | 40.0% | 25.0% | 15.0% | 0.7167 |
| one_class_svm | 50.0% | 93.3% | 100.0% | -6.7% | 0.74 |
| isolation_forest | 30.0% | 20.0% | 0.0% | 20.0% | 0.6467 |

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
| unknown__shoulder_press__shoulder_press_2 | 1 | incomplete_extension | 30.609 | peak joint speed high (634.7, 112%); up/down tempo balance low (1.1, 0%); extension at the top low (157.3, 0%) |
| unknown__shoulder_press__shoulder_press_2 | 2 | incomplete_extension | 25.329 | peak joint speed high (573.2, 105%); up/down tempo balance low (0.7, 2%); repetition duration low (1.1, 1%) |
| unknown__shoulder_press__shoulder_press_2 | 6 | incomplete_extension | 15.715 | extension at the top low (108.0, 73%); range of motion low (66.2, 17%); peak joint speed high (273.6, 5%) |
| unknown__shoulder_press__shoulder_press_2 | 10 | incomplete_extension | 106.488 | peak joint speed high (827.7, 90%); up/down tempo balance high (2.8, 8%); extension at the top low (146.0, 2%) |
| unknown__shoulder_press__shoulder_press_2 | 11 | incomplete_extension | 47.825 | peak joint speed high (624.8, 82%); up/down tempo balance high (2.9, 21%); extension at the top low (146.0, 3%) |
| unknown__shoulder_press__shoulder_press_2 | 12 | incomplete_extension | 69.505 | peak joint speed high (715.4, 91%); up/down tempo balance high (2.3, 7%); extension at the top low (138.1, 5%) |
| unknown__shoulder_press__shoulderpress | 1 | not_measurable | 21.795 | up/down tempo balance high (3.7, 90%); peak joint speed high (349.2, 12%); repetition duration low (2.0, 1%) |

## Limitation

Correct and incorrect examples come from different sources. The one-class design keeps that out of the fitting, but it cannot be removed from the evaluation. A held-out set of incorrect repetitions filmed under the same conditions as the training data would close the gap; until then the attributable margin is the honest figure to quote.

## Features used

- `rom_deg` — range of motion
- `peak_flexion_deg` — depth of flexion
- `peak_extension_deg` — extension at the top
- `duration_s` — repetition duration
- `tempo_ratio` — up/down tempo balance
- `peak_velocity_dps` — peak joint speed

All of these are angles, durations or ratios. None carries absolute image scale, so none can encode camera distance or frame size directly.