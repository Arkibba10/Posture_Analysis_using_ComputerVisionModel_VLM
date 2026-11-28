# Form anomaly detection: deadlift

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 31 (25 train, 6 held out), split 80:20 by video
- Good repetitions: 61 kept of 64
- Incorrect repetitions: 10 kept of 10 (1 measurable fault, 4 not-measurable control, 5 unlabeled/excluded)

Repetitions removed by quality gate:
- good, viewpoint out of range: 1
- good, range of motion under 20 deg: 2

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 22.2% | 100.0% | 50.0% | 50.0% | 0.8889 |
| one_class_svm | 33.3% | 100.0% | 75.0% | 25.0% | 0.8889 |
| isolation_forest | 11.1% | 100.0% | 25.0% | 75.0% | 1.0 |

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
| unknown__deadlift__deadlift_1 | 3 | nan | 40.271 | peak joint speed high (737.5, 78%); peak trunk lean high (72.6, 18%); depth of flexion high (124.5, 4%) |
| unknown__deadlift__deadlift_2 | 1 | nan | 28.874 | shoulder swing high (91.1, 98%); trunk movement during the rep high (106.8, 30%); peak trunk lean high (110.3, 6%) |
| unknown__deadlift__deadlift_2 | 2 | nan | 33.935 | shoulder swing high (90.5, 67%); trunk movement during the rep high (111.4, 45%); peak trunk lean high (113.2, 14%) |
| unknown__deadlift__deadlift_32 | 3 | not_measurable | 40.271 | peak joint speed high (737.5, 78%); peak trunk lean high (72.6, 18%); depth of flexion high (124.5, 4%) |
| unknown__deadlift__deadlift_4 | 1 | not_measurable | 26.209 | shoulder swing high (90.2, 105%); trunk movement during the rep high (105.8, 37%) |
| unknown__deadlift__deadlift__7516 | 2 | trunk_lean | 24.731 | extension at the top low (136.7, 34%); peak joint speed high (377.9, 18%); average trunk lean high (69.5, 15%) |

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