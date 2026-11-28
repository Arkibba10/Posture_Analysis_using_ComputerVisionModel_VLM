# Form anomaly detection: squat

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 57 (46 train, 11 held out), split 80:20 by video
- Good repetitions: 124 kept of 178
- Incorrect repetitions: 8 kept of 10 (8 measurable fault, 0 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 1
- good, viewpoint out of range: 53
- incorrect, viewpoint out of range: 2

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 13.8% | 37.5% | n/a | n/a | 0.6724 |
| one_class_svm | 41.4% | 75.0% | n/a | n/a | 0.7328 |
| isolation_forest | 6.9% | 12.5% | n/a | n/a | 0.6638 |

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
| unknown__squat__squat_2 | 1 | partial_rom | 28.964 | extension at the top low (139.5, 89%); repetition duration low (1.0, 4%); average trunk lean high (32.1, 4%) |
| unknown__squat__squat_2 | 2 | partial_rom | 29.187 | extension at the top low (139.5, 100%); repetition duration low (1.4, 3%); range of motion low (65.4, 1%) |
| unknown__squat__squats_1 | 2 | partial_rom | 20.106 | shoulder swing high (65.4, 85%); trunk movement during the rep high (22.4, 6%); peak joint speed low (114.9, 5%) |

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