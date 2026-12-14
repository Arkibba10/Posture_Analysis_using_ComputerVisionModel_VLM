# Weak-three strengthening audit

- Scope: bench press, hammer curl and shoulder press.
- This report is read-only with respect to `work/form_model`.
- No weights, thresholds, evaluation code, gate values or validator logic were changed.
- Readiness targets below are data-collection targets, not model thresholds.
- Counts are shown as counts; no rates are inferred for exercises with too few faults.

## Why these three are weak

- Bench press: 0 measurable fault reps, so detection is undefined.
- Hammer curl: 1 measurable fault rep, 5 unlabelled reps, 0 controls and 12/36 held-good reps flagged.
- Shoulder press: all 15 fault reps come from one video and all 4 controls are flagged.

## Bench press

- Canonical source: `work/form_model/bench_press/rep_scores.csv`.
- Good train reps: 66.
- Held-out good reps: 16.
- Fault reps: 0.
- Control reps: 10.
- Unlabelled reps: 0.
- Faults detected: undefined.
- Held-out good reps flagged: 1/16.
- Control reps flagged: 0/10.
- Distinct fault videos: 0.
- Distinct control videos: 3.

### Label issues

- not_measurable with written fault note:
  - `Bench Press.mp4` — Bar coming down too low above throat
  - `Bench press 2.mp4` — Lifting above face , Chest not being exercised
  - `BenchPress.mp4` — Head rising while repping , posture not correct
- Manifest camera views: side view 3

### Video concentration

- Fault reps by video: none

- Flagged held-good reps by video:
  - `data_btc__bench_press__bench_press_20` — 1 reps, 1 flagged

- Flagged control reps by video: none

### Strengthening readiness

- [ ] Human-review all three bench clips; the written notes are not labels yet.
- [ ] Create at least 10 measurable fault reps from at least 3 distinct videos.
- [ ] Keep control reps from at least 3 distinct videos and the same camera/source style as the good pool.
- [ ] Re-run Stage 1 and Stage 2 unchanged into a new metrics root; never overwrite `work/form_model`.

## Hammer curl

- Canonical source: `work/form_model/hammer_curl/rep_scores.csv`.
- Good train reps: 94.
- Held-out good reps: 36.
- Fault reps: 1.
- Control reps: 0.
- Unlabelled reps: 5.
- Faults detected: 0/1.
- Held-out good reps flagged: 12/36.
- Control reps flagged: undefined.
- Distinct fault videos: 1.
- Distinct control videos: 0.

### Label issues

- Blank fault code: `Hammer Curl 3.mov`
- not_measurable with written fault note:
  - `Hammer Curl.mp4` — Arms in bad placement for hammer curl
- Manifest camera views: front view 1, side view 3

### Video concentration

- Fault reps by video:
  - `unknown__hammer_curl__hammercurl` — 1 reps, 0 flagged

- Flagged held-good reps by video:
  - `data_btc__hammer_curl__hammer_curl_12` — 5 reps, 5 flagged
  - `data_crawl__hammer_curl__2` — 3 reps, 3 flagged
  - `data_btc__hammer_curl__hammer_curl_13` — 2 reps, 2 flagged

- Flagged control reps by video: none

### Strengthening readiness

- [ ] Resolve the blank `fault_type_code` for `Hammer Curl 3.mov`.
- [ ] Create at least 10 measurable fault reps from at least 3 distinct videos.
- [ ] Add control reps; the current canonical run has 0 controls for this exercise.
- [ ] Human-review every flagged held-good rep and record whether it is a source/video artifact or a real form issue.
- [ ] Re-run Stage 1 and Stage 2 unchanged into a new metrics root; never overwrite `work/form_model`.

## Shoulder press

- Canonical source: `work/form_model/shoulder_press/rep_scores.csv`.
- Good train reps: 83.
- Held-out good reps: 16.
- Fault reps: 15.
- Control reps: 4.
- Unlabelled reps: 0.
- Faults detected: 10/15.
- Held-out good reps flagged: 9/16.
- Control reps flagged: 4/4.
- Distinct fault videos: 1.
- Distinct control videos: 2.

### Label issues

- not_measurable with written fault note:
  - `Shoulder press.mp4` — the grabbing point of bar is not okay , bar Is also unstable this way
  - `ShoulderPress.mp4` — weights going upwards and outwards , it should be going upwardss in a straight posture
- Manifest camera views: front view 1, side view 2

### Video concentration

- Fault reps by video:
  - `unknown__shoulder_press__shoulder_press_2` — 15 reps, 10 flagged

- Flagged held-good reps by video:
  - `unknown__shoulder_press__906237aa_2e24_48b5_9dda_49ad021a284c` — 7 reps, 7 flagged
  - `data_btc__shoulder_press__shoulder_press_10` — 1 reps, 1 flagged
  - `data_btc__shoulder_press__shoulder_press_15` — 1 reps, 1 flagged

- Flagged control reps by video:
  - `unknown__shoulder_press__shoulder_press` — 2 reps, 2 flagged
  - `unknown__shoulder_press__shoulderpress` — 2 reps, 2 flagged

### Strengthening readiness

- [ ] Human-review all four flagged control reps and their two source videos.
- [ ] Create fault reps from at least 3 distinct videos; currently all 15 come from one video.
- [ ] Add control reps from at least 3 distinct videos and the same camera/source style as the good pool.
- [ ] Adjudicate `incomplete_extension`: require visibly short lockout/extension, not just trunk lean or peak speed.
- [ ] Re-run Stage 1 and Stage 2 unchanged into a new metrics root; never overwrite `work/form_model`.

## Shared rules for the next pass

- Keep the canonical Mahalanobis model as the shipped detector until a new evidence package exists.
- Do not switch models or thresholds just to make these exercises look stronger.
- Keep bad repetitions evaluation-only; never fit the one-class model on them.
- Keep video-level train/held-out separation for any newly collected clips.
- Store new labels and scores in new directories; never overwrite `work/form_model`.
- Use the label guide in `work/eval_metrics/last3_label_guide.md` for human adjudication.
