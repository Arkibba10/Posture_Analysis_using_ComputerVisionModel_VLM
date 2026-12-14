# Form anomaly detection: deadlift

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 14 (11 train, 3 held out), split 80:20 by video
- Good repetitions: 60 kept of 66
- Incorrect repetitions: 10 kept of 10 (1 measurable fault, 4 not-measurable control, 5 unlabeled/excluded)

Repetitions removed by quality gate:
- good, implausible duration: 3
- good, range of motion under 20 deg: 3

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 17.6% | 0.0% | 50.0% | -50.0% | 0.7647 |
| one_class_svm | 82.4% | 100.0% | 100.0% | 0.0% | 0.8824 |
| isolation_forest | 11.8% | 0.0% | 0.0% | 0.0% | 0.8235 |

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
| unknown__deadlift__deadlift_1 | 3 | nan | 39.560 | peak joint speed high (737.5, 77%); peak trunk lean high (72.6, 12%); depth of flexion high (124.5, 7%) |
| unknown__deadlift__deadlift_2 | 1 | nan | 25.919 | shoulder swing high (91.1, 87%); trunk movement during the rep high (106.8, 19%); peak trunk lean high (110.3, 17%) |
| unknown__deadlift__deadlift_2 | 2 | nan | 35.452 | shoulder swing high (90.5, 59%); trunk movement during the rep high (111.4, 30%); peak trunk lean high (113.2, 24%) |
| unknown__deadlift__deadlift_32 | 3 | not_measurable | 39.560 | peak joint speed high (737.5, 77%); peak trunk lean high (72.6, 12%); depth of flexion high (124.5, 7%) |
| unknown__deadlift__deadlift_4 | 1 | not_measurable | 24.417 | shoulder swing high (90.2, 91%); trunk movement during the rep high (105.8, 26%); peak trunk lean high (108.0, 11%) |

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