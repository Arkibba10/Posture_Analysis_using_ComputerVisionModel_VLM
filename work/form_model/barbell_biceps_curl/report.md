# Form anomaly detection: barbell_biceps_curl

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 52 (42 train, 10 held out), split 80:20 by video
- Good repetitions: 122 kept of 175
- Incorrect repetitions: 11 kept of 25 (11 measurable fault, 0 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, keypoint confidence < 0.55: 20
- good, viewpoint out of range: 31
- good, implausible duration: 2
- incorrect, viewpoint out of range: 14

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 11.5% | 72.7% | n/a | n/a | 0.9406 |
| one_class_svm | 34.6% | 100.0% | n/a | n/a | 0.972 |
| isolation_forest | 0.0% | 54.5% | n/a | n/a | 0.993 |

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
| unknown__barbell_biceps_curl__barbell_biceps_curl_3 | 1 | trunk_lean | 45.889 | shoulder swing high (60.9, 53%); trunk movement during the rep high (17.9, 39%); peak trunk lean high (22.0, 22%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_5 | 1 | partial_rom | 38.508 | extension at the top low (141.7, 35%); range of motion low (63.0, 31%); depth of flexion high (78.6, 12%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_5 | 2 | partial_rom | 81.507 | extension at the top low (116.7, 59%); range of motion low (42.9, 25%); depth of flexion high (73.8, 4%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_5 | 3 | partial_rom | 54.954 | extension at the top low (126.8, 53%); range of motion low (51.4, 28%); trunk movement during the rep high (7.1, 10%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_6 | 1 | partial_rom | 60.688 | extension at the top low (114.2, 71%); range of motion low (45.0, 25%); depth of flexion high (69.2, 3%) |
| unknown__barbell_biceps_curl__barbell_biceps_curl_6 | 2 | partial_rom | 79.180 | extension at the top low (103.6, 78%); range of motion low (39.9, 23%); depth of flexion high (63.7, 2%) |
| unknown__barbell_biceps_curl__barbells_bicep_curl_4 | 1 | body_wobble | 49.532 | shoulder swing high (64.4, 95%); extension at the top low (156.4, 3%); range of motion low (93.5, 3%) |
| unknown__barbell_biceps_curl__barbells_bicep_curl_4 | 2 | body_wobble | 28.937 | shoulder swing high (53.2, 94%); extension at the top low (156.1, 6%); up/down tempo balance high (1.6, 3%) |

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