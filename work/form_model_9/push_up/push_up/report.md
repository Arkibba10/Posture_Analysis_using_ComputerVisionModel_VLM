# Form anomaly detection: push_up

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 22 (18 train, 4 held out), split 80:20 by video
- Good repetitions: 169 kept of 411
- Incorrect repetitions: 4 kept of 5 (4 measurable fault, 0 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 34
- good, viewpoint out of range: 208
- incorrect, viewpoint out of range: 1

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 54.2% | 100.0% | n/a | n/a | 0.8646 |
| one_class_svm | 66.7% | 100.0% | n/a | n/a | 0.8333 |
| isolation_forest | 20.8% | 50.0% | n/a | n/a | 0.7917 |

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
| unknown__push_up__push_up | 1 | trunk_lean | 36.552 | peak joint speed high (1106.4, 71%); average trunk lean high (103.0, 9%); extension at the top high (179.6, 8%) |
| unknown__push_up__push_up | 2 | trunk_lean | 33.240 | peak joint speed high (973.0, 73%); repetition duration high (2.4, 18%); extension at the top high (179.6, 5%) |
| unknown__push_up__push_up_4 | 1 | partial_rom | 52.606 | depth of flexion high (147.2, 44%); trunk movement during the rep high (116.8, 35%); range of motion low (32.7, 9%) |
| unknown__push_up__push_up_4 | 2 | partial_rom | 58.448 | depth of flexion high (155.4, 48%); trunk movement during the rep high (125.5, 28%); range of motion low (23.8, 12%) |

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