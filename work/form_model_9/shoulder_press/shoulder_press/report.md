# Form anomaly detection: shoulder_press

Trained on correct-form repetitions only. The model learns the shape of normal execution and scores how far a new repetition sits from it. No incorrect example was used in fitting, so the model cannot have learned to recognise the source of the footage instead of the posture.

## Data

- Good videos: 8 (6 train, 2 held out), split 80:20 by video
- Good repetitions: 30 kept of 34
- Incorrect repetitions: 19 kept of 19 (15 measurable fault, 4 not-measurable control, 0 unlabeled/excluded)

Repetitions removed by quality gate:
- good, viewpoint out of range: 4

## Results

Threshold calibrated to flag 5 percent of the training repetitions.

| Model | Held-out good FPR | Bad detection | Control flag rate | Attributable margin | AUC |
|---|---:|---:|---:|---:|---:|
| mahalanobis | 53.8% | 100.0% | 100.0% | 0.0% | 0.6359 |
| one_class_svm | 100.0% | 100.0% | 100.0% | 0.0% | 0.6513 |
| isolation_forest | 46.2% | 46.7% | 0.0% | 46.7% | 0.5385 |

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
| unknown__shoulder_press__shoulder_press | 1 | not_measurable | 32.400 | shoulder swing high (154.5, 70%); trunk movement during the rep high (9.1, 20%); average trunk lean low (8.0, 5%) |
| unknown__shoulder_press__shoulder_press | 2 | not_measurable | 32.763 | shoulder swing high (148.7, 53%); trunk movement during the rep high (10.0, 33%); peak trunk lean low (10.6, 6%) |
| unknown__shoulder_press__shoulder_press_2 | 1 | incomplete_extension | 26.936 | peak joint speed high (634.7, 87%); shoulder swing high (137.8, 18%); extension at the top low (157.3, 2%) |
| unknown__shoulder_press__shoulder_press_2 | 2 | incomplete_extension | 25.363 | peak joint speed high (573.2, 70%); average trunk lean high (23.1, 11%); peak trunk lean high (24.3, 8%) |
| unknown__shoulder_press__shoulder_press_2 | 3 | incomplete_extension | 17.931 | trunk movement during the rep high (7.8, 27%); repetition duration low (1.1, 25%); peak joint speed high (386.0, 18%) |
| unknown__shoulder_press__shoulder_press_2 | 4 | incomplete_extension | 68.027 | trunk movement during the rep high (14.4, 62%); extension at the top low (126.0, 23%); repetition duration low (1.2, 10%) |
| unknown__shoulder_press__shoulder_press_2 | 5 | incomplete_extension | 65.588 | shoulder swing low (42.9, 48%); extension at the top low (113.6, 27%); trunk movement during the rep high (10.0, 26%) |
| unknown__shoulder_press__shoulder_press_2 | 6 | incomplete_extension | 95.282 | trunk movement during the rep high (15.8, 59%); extension at the top low (108.0, 34%); repetition duration low (1.3, 6%) |
| unknown__shoulder_press__shoulder_press_2 | 7 | incomplete_extension | 20.719 | extension at the top low (119.8, 78%); repetition duration low (1.4, 19%); depth of flexion low (20.1, 8%) |
| unknown__shoulder_press__shoulder_press_2 | 8 | incomplete_extension | 18.074 | extension at the top low (128.6, 54%); repetition duration low (1.3, 22%); depth of flexion low (17.9, 8%) |
| unknown__shoulder_press__shoulder_press_2 | 9 | incomplete_extension | 27.222 | extension at the top low (128.6, 43%); trunk movement during the rep high (7.4, 20%); repetition duration low (1.3, 17%) |
| unknown__shoulder_press__shoulder_press_2 | 10 | incomplete_extension | 213.896 | trunk movement during the rep high (20.9, 49%); peak joint speed high (827.7, 34%); shoulder swing high (151.6, 7%) |
| unknown__shoulder_press__shoulder_press_2 | 11 | incomplete_extension | 122.816 | trunk movement during the rep high (17.6, 57%); peak joint speed high (624.8, 25%); up/down tempo balance high (2.9, 9%) |
| unknown__shoulder_press__shoulder_press_2 | 12 | incomplete_extension | 83.248 | peak joint speed high (715.4, 60%); trunk movement during the rep high (7.9, 8%); extension at the top low (138.1, 7%) |
| unknown__shoulder_press__shoulder_press_2 | 13 | incomplete_extension | 15.785 | extension at the top low (138.1, 38%); repetition duration low (1.1, 24%); peak trunk lean low (4.2, 21%) |
| unknown__shoulder_press__shoulder_press_2 | 14 | incomplete_extension | 33.221 | extension at the top low (110.1, 53%); shoulder swing low (53.4, 44%); repetition duration low (1.4, 12%) |
| unknown__shoulder_press__shoulder_press_2 | 15 | incomplete_extension | 30.099 | shoulder swing low (56.4, 49%); extension at the top low (117.4, 40%); repetition duration low (1.3, 12%) |
| unknown__shoulder_press__shoulderpress | 1 | not_measurable | 24.206 | up/down tempo balance high (3.7, 79%); peak joint speed high (349.2, 9%); repetition duration low (2.0, 7%) |
| unknown__shoulder_press__shoulderpress | 2 | not_measurable | 32.549 | trunk movement during the rep high (11.2, 56%); peak joint speed high (483.6, 38%); shoulder swing low (100.0, 4%) |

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