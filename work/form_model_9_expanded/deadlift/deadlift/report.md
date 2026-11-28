# Form anomaly detection: deadlift

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 21 (17 train, 4 held out), split 80:20 by video
- Good repetitions: 41 kept of 64
- Incorrect repetitions: 7 kept of 10 (1 measurable fault, 3 not-measurable control, 3 unlabeled/excluded)

Repetitions removed by quality gate:
- good, viewpoint out of range: 21
- good, range of motion under 20 deg: 2
- incorrect, viewpoint out of range: 3

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 14.3% | 100.0% | 33.3% | 66.7% | 0.8571 |
| one_class_svm | 42.9% | 100.0% | 66.7% | 33.3% | 1.0 |
| isolation_forest | 14.3% | 100.0% | 0.0% | 100.0% | 1.0 |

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
| unknown__deadlift__deadlift_1 | 3 | nan | 258.847 | peak joint speed high (737.5, 101%); depth of flexion high (124.5, 1%); range of motion low (50.6, 1%) |
| unknown__deadlift__deadlift_32 | 3 | not_measurable | 258.847 | peak joint speed high (737.5, 101%); depth of flexion high (124.5, 1%); range of motion low (50.6, 1%) |
| unknown__deadlift__deadlift__7516 | 2 | trunk_lean | 38.050 | peak joint speed high (377.9, 72%); extension at the top low (136.7, 20%); shoulder swing high (44.7, 17%) |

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