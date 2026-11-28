# Controls, significance, and reporting order

All numbers use fixed Stage 2 metrics (geometric masking, robust p5/p95 ranges) and a
one-class fit on good repetitions only. The Mahalanobis threshold is calibrated to flag
5% of the training reps. Bad reps are used for evaluation only.

## Fisher exact tests (Mahalanobis detection vs control flag rate)

| Exercise | Fault reps detected | Control reps flagged | p | p after 2 comparisons |
|---|---:|---:|---:|---:|
| lat_pulldown | 10/11 (91%) | 10/21 (48%) | 0.023 | **0.046** |
| barbell_biceps_curl | 8/11 (73%) | 10/21 (48%) | 0.266 | 0.531 |

The 10 controls are pooled across pull-up (6/12), lat pulldown (3/6) and deadlift (1/3).
The same 21 control reps are used for both tests, so comparing two exercises is the
relevant multiplicity correction.

## Reporting order

1. **Lead with lat pulldown.** 10/11 detection against a 48% control floor, Fisher p =
   0.023; p = 0.046 after correcting for two exercises. Borderline but reportable, with
   the correction stated.
2. **Report curl as an underpowered case.** 8/11 detection, p = 0.266. The 95%
   intervals (43–90% vs 28–68%) overlap heavily. There is no evidence here that curl
   faults are detected above the camera effect. Eight of eleven reps is the honest way
   to quote it; each rep is ~9 points.
3. **Do not quote percentages for pull-up or deadlift.** One labelled fault rep each.
   Their control reps contribute to the pooled 10/21 estimate only.
4. **State the attribution ceiling with the detection result.** Lat pulldown detection
   is validated (p = 0.023, 0.046 corrected); the metric the flag is attributed to is
   not. See the trunk-lean finding below.

## The 48% control rate is a result, not a footnote

Roughly half of repetitions with no measurable fault are flagged because the footage
comes from a different camera. That is the limitation the earlier single-source analysis
missed, and it is the direct evidence for the "same conditions" recording requirement in
the future-work section: same camera, framing, performer and lighting between the
reference set and the evaluated set, or the comparison is confounded.

## Feature-decomposition check (flagged faults vs flagged controls)

Group-and-count over `flagged_reps.csv`, using the Mahalanobis per-feature contribution
`top_feature_pretty` and the up-to-three contributors in `top_contributors`.

**Lat pulldown** (10 flagged faults, 3 flagged controls):

| Feature | Faults: top feature | Faults: any contributor | Controls: top feature | Controls: any contributor |
|---|---:|---:|---:|---:|
| depth of flexion | 5/10 | 9/10 | 3/3 | 3/3 |
| repetition duration | 3/10 | 5/10 | 0/3 | 2/3 |
| extension at the top | 1/10 | 3/10 | 0/3 | 0/3 |
| peak joint speed | 1/10 | 4/10 | 0/3 | 1/3 |
| range of motion | 0/10 | 1/10 | 0/3 | 2/3 |
| trunk lean (any of the three) | 0/10 | 2/10 | 0/3 | 0/3 |

The clean mechanistic split was **not** found. Flagged controls do not fire on
"camera-only" features: their dominant contributor is the same flexion metric that
dominates flagged faults. Timing features appear on both sides (duration in 5/10 faults
and 2/3 controls; peak speed in 4/10 faults and 1/3 controls). The labelled trunk-lean
faults rarely flag on a trunk-lean feature at all (2/10). So the lat pulldown margin is
supported by the rate difference and its p-value, **not** by a demonstrated difference
in the features driving the flags. State that limitation rather than implying the two
mechanisms are separable.

### The sharper finding: detection is validated, attribution is not

All 10 flagged lat pulldown faults are labelled `trunk_lean`, yet only 2/10 have any
trunk-lean feature among their three contributors. The **first** flagged fault is
representative:

> `unknown__lat_pulldown__lat_pulldown_5`, rep 1, score 28.18.
> Top feature: **depth of flexion**.
> Contributors: depth of flexion low (17.1, 31%); extension at the top low (147.3, 22%);
> peak joint speed high (292.0, 21%).

The rep is correctly separated from correct form, but the reason given is flexion and
speed — not lean. The next rows repeat the pattern: rep 2 is attributed to extension at
the top (80%), and `lat_pulldown_6` rep 1 to flexion high (27%) with trunk movement only
secondary (21%).

The manifest explains it. The three `trunk_lean` videos carry **opposite** faults under
one code:

| File | Human description | Direction |
|---|---|---|
| `Lat Pulldown 6.mov` | "Body should be more leaned back..." | insufficient lean |
| `Lat pulldown 5.mp4` | "Body should be more leaned back" | insufficient lean |
| `Lat pulldown 1.mp4` | "body leaning back way too much" | excess lean |

`trunk_lean_mean_deg` is configured `upper_only`, so insufficient lean can never fire it.
The model detects the reps through flexion — the pull path changes with trunk angle, so
flexion is a correlate, not the cause the human named.

This is an honest ceiling for the phase: the flag is right, the explanation attached to
it is not. It matters more for a feedback system than for a detector, because the VLM
explains the flag using that attribution. Two future-work items follow directly: split
`trunk_lean` into excess and insufficient codes so the one-sided check can fire correctly,
and validate attribution separately from detection once each fault type has enough
labelled reps.

**Curl** (8 flagged faults, 0 flagged controls): extension at the top fires in 7/8 and
range of motion in 6/8. With no flagged curl control, no within-exercise comparison of
mechanisms is possible — another reason curl cannot lead.

**Pull-up / deadlift:** 1 labelled fault each; insufficient for any feature comparison.

## Practical cautions

- The control estimate rests on 21 reps from three exercises. It is a conservative
  bound, not a clean measurement of camera shift: flagged controls are attributed to
  form-shaped metrics too.
- Isolation forest reaches AUC 0.993 on curl but detects 6/11 at the 5% FPR threshold.
  That is a threshold choice, not a ranking failure; `--target-fpr` was left at 0.05.
- Curl has no surviving `not_measurable` reps. Its control column is `n/a`; the 10/21
  estimate above is borrowed from other exercises.
