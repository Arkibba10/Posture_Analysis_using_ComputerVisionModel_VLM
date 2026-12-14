# Weak-three label guide

- Purpose: human adjudication of bench press, hammer curl and shoulder press clips.
- Use this only to decide what the videos truly show.
- Do not relabel clips merely to improve a detection count.
- Do not change model weights, thresholds, gate values, evaluation code or the validator.
- Do not overwrite anything under `work/form_model`.
- Store new decisions in a new decision log, never in the rater package.

## Workflow

- Open the manifest row for the clip.
- Watch the full clip once without pausing.
- Watch it again and pause at the clear bottom and top positions.
- Decide whether the written note is actually visible in the video.
- Assign one existing fault code, or keep `not_measurable`.
- Record one short evidence sentence describing the visible observation.
- If the needed body part is hidden, keep `not_measurable`.
- If no existing code matches the visible fault, keep `not_measurable`.
- Treat every decision as video-level; do not label individual reps from notes alone.
- Keep newly collected fault and control videos in separate, clearly named source folders.
- Keep video-level train/held-out separation in the next evidence package.

## Existing fault codes

- `not_measurable` — the note may be real, but the current pose-derived features cannot observe it reliably.
- `partial_rom` — the movement visibly fails to reach a sufficient range of motion.
- `trunk_lean` — excessive trunk lean or trunk movement is clearly visible.
- `shoulder_swing` — the upper arm or shoulder visibly travels outside the expected plane.
- `incomplete_extension` — the top lockout or extension is visibly short.
- `body_wobble` — the whole body visibly shifts or loses stability through the repetition.

## Decision log columns

- `filename`
- `exercise`
- `decision`
- `evidence`
- `reviewer`
- `date`
- `keep_as_control`

- A blank decision template is at `work/eval_metrics/last3_label_decisions_template.csv`.
- The `candidate_code_if_note_confirmed` column is only a prompt; it is not a final label.
- Fill `decision` only after checking the contact sheet for that clip.

## Bench press

- Current blocker: 0 measurable fault reps; detection is undefined.
- `Bench Press.mp4` — note says the bar comes down too low above the throat.
  - Check whether this is excessive descent, unsafe bar path, or simply a camera illusion.
  - Use `partial_rom` only if the descent or ascent range is visibly insufficient.
  - Otherwise keep `not_measurable`.
- `Bench press 2.mp4` — note says lifting above the face and the chest is not being exercised.
  - Check whether the press range is visibly shortened or misdirected.
  - Use `partial_rom` only if reduced range is directly visible.
  - Otherwise keep `not_measurable`.
- `BenchPress.mp4` — note says the head rises during the rep.
  - Use `trunk_lean` only if trunk movement is clearly visible and distinguishable from head motion.
  - Otherwise keep `not_measurable`.
- New data target: at least 10 measurable fault reps from at least 3 distinct videos.
- Keep bench controls from at least 3 distinct videos.

## Hammer curl

- Current blocker: 1 measurable fault rep, 5 unlabelled reps, 0 controls, and 12/36 held-good reps flagged.
- `Hammer Curl 3.mov` — fault code is blank.
  - This must be adjudicated before the next evidence package.
  - Watch the clip and assign an existing code or `not_measurable`.
- `Hammer Curl.mp4` — note says the arms are in bad placement.
  - Grip and arm placement are not directly observable from the current feature set.
  - Keep `not_measurable` unless a visible shoulder swing or range fault is present.
- `Hammer curl2_.mp4` and `HammerCurl.mp4` — note says arms wobble and hands come back.
  - Use `shoulder_swing` only when backward hand travel or shoulder swing is clear and repeatable.
  - Do not label camera perspective as shoulder swing.
- Flag audit:
  - Review every held-good rep flagged by the canonical model.
  - Mark each as source/video artifact, real form issue, or uncertain.
  - Cluster flags by video id before drawing any conclusion.
- New data target: at least 10 measurable fault reps from at least 3 distinct videos.
- Add control reps; at least 3 distinct control videos are needed.

## Shoulder press

- Current blocker: all 15 fault reps come from one video and all 4 controls are flagged.
- `Shoulder press 2.mov` — labelled `incomplete_extension`.
  - Confirm that the top lockout is visibly short.
  - If extension reaches full lockout but trunk lean or peak speed dominates, do not keep `incomplete_extension`.
  - Use `trunk_lean` only if excessive trunk lean is clearly visible.
  - Use `body_wobble` only if whole-body instability is clearly visible.
  - Otherwise keep `not_measurable` and collect a clearer fault clip.
- `Shoulder press.mp4` and `ShoulderPress.mp4` — labelled `not_measurable` controls.
  - Confirm that both clips actually show clean repetitions.
  - If a clip is not clean, relabel it with the visible fault.
  - If a clip is clean, keep it as a control; being flagged is evidence of the camera/source floor.
- Label-to-feature rule:
  - `incomplete_extension` requires a visible lockout problem.
  - Trunk movement or peak speed alone is not evidence of incomplete extension.
- New data target: fault reps from at least 3 distinct videos.
- Add clean controls from at least 3 distinct videos.

## After adjudication

- Compare the new decision log against `work/eval_metrics/last3_audit.md`.
- Re-run Stage 1 and Stage 2 unchanged on new or re-shot videos.
- Write outputs to a new directory, never `work/form_model`.
- Generate a new read-only audit with:
  - `python code/audit_last3.py --out work/eval_metrics/last3_audit.md`
- Only then discuss any model or threshold decision in a separate, explicitly approved step.
