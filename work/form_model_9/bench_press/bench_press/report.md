# Form anomaly detection: bench_press

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 7 (6 train, 1 held out), split 80:20 by video
- Good repetitions: 18 kept of 28
- Incorrect repetitions: 10 kept of 11 (0 measurable fault, 10 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 8
- good, viewpoint out of range: 2
- incorrect, viewpoint out of range: 1

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 0.0% | n/a | 50.0% | n/a | n/a |
| one_class_svm | 33.3% | n/a | 90.0% | n/a | n/a |
| isolation_forest | 0.0% | n/a | 0.0% | n/a | n/a |

> No measurable-fault repetitions were available for this exercise, so detection and AUC are not defined.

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
| unknown__bench_press__bench_press | 3 | not_measurable | 13.965 | repetition duration low (0.5, 24%); range of motion low (88.2, 16%); extension at the top low (136.3, 14%) |
| unknown__bench_press__bench_press | 4 | not_measurable | 24.444 | depth of flexion high (103.3, 51%); range of motion low (37.1, 39%); trunk movement during the rep low (9.9, 6%) |
| unknown__bench_press__bench_press | 5 | not_measurable | 19.826 | depth of flexion high (89.0, 40%); range of motion low (62.2, 24%); repetition duration low (0.5, 20%) |
| unknown__bench_press__bench_press_2 | 1 | not_measurable | 20.500 | repetition duration high (3.8, 58%); up/down tempo balance low (0.2, 11%); extension at the top high (180.0, 9%) |
| unknown__bench_press__benchpress | 1 | not_measurable | 13.376 | repetition duration high (3.8, 76%); shoulder swing high (136.6, 10%); trunk movement during the rep low (14.8, 6%) |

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