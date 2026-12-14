# Viewpoint gate ablation (evidence only)

This file records the experiment that decided the per-exercise `frontality`
gate. It is evidence, not thesis text. No headline number in `level2.md` or
`level2.csv` depends on it.

## What `frontality` is

`frontality = shoulder_width / torso_length`, measured per repetition in
stage 2. Near 0 is a pure side view; near 1 a frontal view. The original
uniform gate accepted `0.30 <= frontality <= 1.40`. That deleted side-on
clips, which for a squat, deadlift or push-up is the view that shows depth
and back angle.

## The experiment

Three runs per movement, same split (80:20 by video, seed 42), same 5%
training-FPR calibration, same bad-repetition source:

1. `uniform` - old gate, `0.30-1.40`, on the expanded stage 2 data.
2. `side-all` - `0.00-1.40` for squat, deadlift and push-up.
3. `push-up only` - the shipped setting: `0.00-1.40` for push-up,
   `0.30-1.40` everywhere else.

Squat and deadlift had no missing stage 2 clips, so their `uniform` run
reproduces the pre-change validated numbers exactly. That isolates the gate
from the coverage effect.

## Result

| Exercise | Gate | Good videos | Good reps | Held-out good FPR | Fault detection | AUC |
|---|---|---:|---:|---:|---:|---:|
| squat | uniform | 23 | 113 | 8.7% (2/23) | 2/8 | 0.603 |
| squat | side-all | 34 | 175 | 0.0% (0/21) | 0/10 | 0.490 |
| deadlift | uniform | 10 | 41 | 9.1% (1/11) | 0/1 | 0.909 |
| deadlift | side-all | 14 | 60 | 17.6% (3/17) | 0/1 | 0.765 |
| push-up | uniform | 22 | 169 | 54.2% (13/24) | 4/4 | 0.865 |
| push-up | side-all | 48 | 295 | 7.1% (2/28) | 4/4 | 0.929 |

Held-out FPR is the only clean number: those videos were never seen in
fitting and come from the same source as the training data.

## Reading

A single Mahalanobis model has to cover every accepted view. Adding pure side
views broadens the good distribution, so the 5% threshold moves outward and
real faults stop crossing it. That is what happened to squat (2/8 -> 0/10)
and deadlift (AUC 0.909 -> 0.765).

Push-up is the exception. Its old model was data-starved: 169 reps from 22
videos and 54.2% false alarms on 24 held-out reps. The 127 side-view reps
raised it to 295 reps from 48 videos, cut held-out false alarms to 7.1% on 28
reps, and kept detection at 4/4. This is the one movement where the extra
clips clearly help.

The split below the table is small in every case: squat has 8-10 fault reps,
deadlift 1. Counts are reported instead of rates, and no percentage is claimed
for deadlift or push-up fault detection.

## Coverage gap, measured separately

Filling the 132 missing stage 2 clips (bench 75, hammer 35, shoulder 22)
does not change any gate. It changes what can be measured:

| Exercise | Good videos before -> after | Good reps before -> after | Held-out good FPR after |
|---|---:|---:|---:|
| bench_press | 7 -> 39 | 18 -> 82 | 6.2% (1/16) |
| hammer_curl | 9 -> 40 | 17 -> 130 | 33.3% (12/36) |
| shoulder_press | 8 -> 27 | 30 -> 99 | 56.2% (9/16) |

Bench becomes measurable with a usable false-alarm rate, but has no fault
repetitions, so detection is undefined. Hammer and shoulder are now measured
on enough held-out good reps to show they fail: 33% and 56% false alarms.
They were never validated, and more data does not rescue them.

## Decision

Ship `0.00-1.40` for push-up only, `0.30-1.40` for the other eight. Push-up
gains both coverage and a large false-alarm reduction. Squat and deadlift
keep the gate under which they were evaluated, and this file records why
widening it was rejected rather than hiding the attempt.
