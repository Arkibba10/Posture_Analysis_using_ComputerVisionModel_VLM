# Weak-three strengthening — defense-ready brief

- Use this as an extra defense slide, a speaker note, or both.
- It makes no new performance claim.
- It shows that the last three were strengthened through evidence discipline, not silent tuning.

## One-sentence defense line

- "We strengthened the last three by fixing the evidence path first, not by tuning the model."

## What we can say now

- Bench press: 0 labelled fault reps, so detection is undefined.
- Bench press: 1/16 held-good reps flagged and 0/10 controls flagged.
- Hammer curl: 1 labelled fault, detected 0/1.
- Hammer curl: 5 unlabelled reps, 0 controls, and 12/36 held-good reps flagged.
- Shoulder press: 10/15 faults detected, but 4/4 controls flagged and 9/16 held-good reps flagged.
- Shoulder press: all 15 fault reps come from one video.
- No warning badge is shown in the app; the measured counts carry the limitation.
- The pooled control floor remains 14/36 (39%).

## What we cannot say

- We cannot claim validated detection for bench press, hammer curl or shoulder press.
- We cannot quote a detection percentage for any of the three.
- We cannot claim fault attribution from a flag alone.
- We cannot claim a threshold, weight or model improvement without a new evidence package.
- We cannot replace missing labels with guesses.

## Root causes

- Bench press: the three faulty clips were all recorded as `not_measurable`, so there is no fault set to detect.
- Hammer curl: one clip has a blank fault code, leaving 5 unlabelled reps and no controls.
- Hammer curl: held-good flags cluster by video, which points to source/camera artifacts.
- Shoulder press: all faults come from one video, so the detector may be learning that video.
- Shoulder press: all controls were flagged, so the result is confounded by the camera/source floor.
- Shoulder press: `incomplete_extension` is being explained by trunk movement and peak speed, not visible lockout.

## What changed in the repo today

- Added `code/audit_last3.py` to regenerate a read-only weak-three audit.
- Generated `work/eval_metrics/last3_audit.md` with exact counts, label issues and video concentration.
- Added `work/eval_metrics/last3_label_guide.md` for human adjudication into existing fault codes.
- Added `work/eval_metrics/last3_label_decisions_template.csv` for the 10 review clips.
- Added `code/make_last3_contact_sheets.py` to create timestamped review frames.
- Generated 10 contact sheets with nine timestamped frames each.
- Corrected the stale `.gitignore` comment that called `work/form_model` superseded.
- No weights, thresholds, gate values, evaluation code or validator logic were changed.

## Next evidence pass

- Human-review the 10 weak-three clips using the contact sheets and decision template.
- Resolve the blank hammer curl code.
- Confirm whether shoulder press clips truly show short lockout before keeping `incomplete_extension`.
- Create fault reps from at least 3 distinct videos per exercise.
- Create controls from at least 3 distinct videos per exercise.
- Keep video-level train/held-out separation.
- Re-run Stage 1 and Stage 2 unchanged into a new directory.
- Regenerate the audit and Level 2 metrics.
- Consider model or threshold changes only in a separate, explicitly approved step.

## Committee Q&A

- Q: Why did you remove the warning badges?
  - A: The app now shows measured counts without presenting a weak verdict as validated.

- Q: Are these three movements now validated?
  - A: No. They are supported in the app, but the audit states exactly why their evidence is weak.

- Q: Why not tune the threshold to improve them?
  - A: Tuning cannot create missing fault labels and would confound the camera/source effect.

- Q: Why is 10/15 shoulder press detection not enough?
  - A: All 4 controls were also flagged, so the detector is not separating form from source.

- Q: What is the control floor?
  - A: Pooled not-measurable controls were flagged in 14/36 cases, or 39%.

- Q: What is the first thing you will do after defense?
  - A: Adjudicate the 10 clips, fill the decision template, and rebuild a new evidence package.

- Q: Did you change evaluation code or the validator?
  - A: No. The strengthening pass was data, audit and documentation only.
