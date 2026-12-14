# Thesis edit sheet — canonical expanded run

This sheet lists every place in `Defense Report V5.pdf` that states a Level 2
(detection) number affected by the expanded run, with exact old and new text.
The thesis source is not on disk, so this is the paste-ready record of what
changed. All numbers come from `work/form_model` and are reproduced by
`code/level2_metrics.py` into `work/eval_metrics/level2.md`.

## What changed

| Quantity | Before | After | Why |
|---|---|---|---|
| Pooled control floor | 10/21 (48%) | **14/36 (39%)** | Bench, push-up and shoulder-press controls are now scored. |
| Lat pulldown vs floor | p = 0.023, 0.046 corrected | **p = 0.004, 0.009 corrected** | Same test, new pooled control denominator. |
| Barbell curl vs floor | p = 0.266, 0.531 corrected | **p = 0.083, 0.167 corrected** | Same test, new pooled control denominator. |
| Lat pulldown attributable margin | 0.43 | **0.52** | 0.91 − 0.39. |
| Exercises with measured counts | 4 | **9** | Missing stage-2 clips were scored. |
| Push-up held-out false alarms | 13/24 (earlier run) | **2/28** | Side views accepted for push-up only. |

## What did **not** change

- Lat pulldown detection **10/11**, held-out false alarms **1/6**, AUC **0.849**.
- Barbell curl detection **8/11**, held-out false alarms **3/26**, AUC **0.941**.
- Table 5.4 precision/recall/F1. The lat and curl repetition scores are
  byte-identical to the validated run (max score difference 0.0), so the
  headline and the rating package still stand.
- Feedback, validator, runtime and end-to-end numbers. They are not part of
  this run and were not touched.
- `binary_verdict_analysis.md`. It comes from the returned rater forms, not
  from the model run, so it cannot be regenerated here.

---

## 1. Abstract (line 164)

**Old**

> we used control repetitions to measure a camera floor: about 48% (10 of 21) of repetitions with no measurable fault were still flagged. Against this floor, lat pulldown is our main result, with 10 of 11 faults flagged, 1 of 6 held out correct repetitions flagged and an AUC of 0.849 (p = 0.046 after correction).

**New**

> we used control repetitions to measure a camera floor: about 39% (14 of 36) of repetitions with no measurable fault were still flagged. Against this floor, lat pulldown is our main result, with 10 of 11 faults flagged, 1 of 6 held out correct repetitions flagged and an AUC of 0.849 (p = 0.009 after correction).

---

## 2. §4.3.2 Data Used for the Form Study (line 943)

**Old**

> There are also 21 control repetitions in total: 12 from pull up, 6 from lat pulldown and 3 from deadlift. Form models were fitted for seven exercises, but lat pulldown and barbell biceps curl are the only two with enough faulty repetitions to report rates.

**New**

> There are also 36 control repetitions in total: 12 from pull up, 6 from lat pulldown, 3 from deadlift, 10 from bench press, 1 from push up and 4 from shoulder press. Form models were fitted for all nine exercises, but lat pulldown and barbell biceps curl are the only two with enough faulty repetitions to report the headline rates; the rest are reported as counts.

---

## 3. Table 5.3 (line 1426)

**Old**

```
Exercise        Faults flagged                 Held out good flagged          AUC    p vs control (corrected)
Lat pulldown    10 of 11 [0.62, 0.98]          1 of 6  [0.03, 0.56]           0.849  0.046
Barbell curl    8 of 11  [0.43, 0.90]          3 of 26 [0.04, 0.29]           0.941  0.531
Control (pooled) 10 of 21 flagged [0.28, 0.68]
```

**New**

```
Exercise        Faults flagged                 Held out good flagged          AUC    p vs control (corrected)
Lat pulldown    10 of 11 [0.62, 0.98]          1 of 6  [0.03, 0.56]           0.849  0.009
Barbell curl    8 of 11  [0.43, 0.90]          3 of 26 [0.04, 0.29]           0.941  0.167
Control (pooled) 14 of 36 flagged [0.25, 0.55]
```

---

## 4. Paragraph after Table 5.3 — lat pulldown (line 1429)

**Old**

> Lat pulldown gives the main result. The form model flagged 10 of 11 expert labelled faults, while the camera floor measured on control repetitions is 10 of 21, or about 48%. The difference is significant (p = 0.023, two sided Fisher exact test; p = 0.046 after Bonferroni correction). The attributable margin for lat pulldown is about 0.43 (0.91 minus 0.48).

**New**

> Lat pulldown gives the main result. The form model flagged 10 of 11 expert labelled faults, while the camera floor measured on control repetitions is 14 of 36, or about 39%. The difference is significant (p = 0.004, two sided Fisher exact test; p = 0.009 after Bonferroni correction). The attributable margin for lat pulldown is about 0.52 (0.91 minus 0.39).

---

## 5. Paragraph after Table 5.3 — barbell curl (line 1437)

**Old**

> For barbell curl, the model flagged 8 of 11 faults and 3 of 26 held out correct repetitions, with an AUC of 0.941. The detection count is not significantly above the camera floor (p = 0.266; p = 0.531 after correction).

**New**

> For barbell curl, the model flagged 8 of 11 faults and 3 of 26 held out correct repetitions, with an AUC of 0.941. The detection count is not significantly above the camera floor (p = 0.083; p = 0.167 after correction).

---

## 6. Camera-floor paragraph (line 1441)

**Old**

> The camera floor is the most important number in this table. The control repetitions are pooled across exercises: 6 of 12 for pull up, 3 of 6 for lat pulldown and 1 of 3 for deadlift were flagged.

**New**

> The camera floor is the most important number in this table. The control repetitions are pooled across the exercises that have them: 6 of 12 for pull up, 3 of 6 for lat pulldown, 1 of 3 for deadlift and 4 of 4 for shoulder press were flagged, while none of the 10 bench press and the single push up control repetition was flagged.

---

## 7. §5.3.3 title (line 1470 and TOC line 112)

Keep the existing title to avoid renumbering, or rename and let Word refresh
the table of contents:

**Old:** `5.3.3 Sensitivity to a Larger Video Pool`
**New:** `5.3.3 Coverage on the Larger Video Pool`

---

## 8. §5.3.3 opening and Table 5.5 (lines 1471–1495)

**Old**

> As a secondary check, the study was repeated on a larger pool. In total 682 archive videos were processed, of which 106 produced no repetitions, leaving 576 videos with measurable repetitions. The models were fitted again under two gate settings: the strict gate of the main study and a wider gate that lets more videos through. These runs do not replace the main result above. Table 5.5 shows the two main exercises.
>
> Table 5.5: Larger video pool, strict and wide gates (secondary analysis).
> *(table: Lat pulldown 31/48, 11 of 11 / 9 of 15, 3 of 7, 1 of 15; Barbell curl 69/86, 11 of 11 / 9 of 16, 1 of 1, 2 of 30)*
>
> With the strict gate, the larger pool flagged every fault for both exercises, but it also flagged all 6 lat pulldown control repetitions. Since control faults cannot be measured, this means the strict run cannot separate fault detection from camera differences. The wide gate brought in more videos, but detection dropped to 9 of 15 for lat pulldown and 9 of 16 for barbell curl. The main lesson is that more videos did not make up for poorer viewpoints: the quality of the camera view matters more than the number of videos.

**New**

> The model described above was refitted on every scored repetition in the expanded pool, with one change to the quality checks: side views are accepted for push up only. The held-out lat pulldown and barbell curl repetition scores are unchanged, so the headline results in Table 5.3 and Table 5.4 still hold. Table 5.5 gives coverage and counts for all nine exercises.
>
> Table 5.5: Coverage and held-out counts for all nine exercises in the shipped model. AUC is omitted where there is at most one labelled fault repetition.
>
> | Exercise | Good videos | Good reps (train / held out) | Faults flagged | Held-out good flagged | Controls flagged | AUC |
> |---|---:|---:|---:|---:|---:|---:|
> | Lat pulldown | 28 | 59 (53 / 6) | 10/11 | 1/6 | 3/6 | 0.849 |
> | Barbell curl | 52 | 122 (96 / 26) | 8/11 | 3/26 | — | 0.941 |
> | Squat | 23 | 113 (90 / 23) | 2/8 | 2/23 | — | 0.603 |
> | Push up | 48 | 295 (267 / 28) | 4/4 | 2/28 | 0/1 | 0.929 |
> | Pull up | 27 | 210 (164 / 46) | 1/1 | 9/46 | 6/12 | — |
> | Deadlift | 10 | 41 (30 / 11) | 0/1 | 1/11 | 1/3 | — |
> | Hammer curl | 40 | 130 (94 / 36) | 0/1 | 12/36 | — | — |
> | Shoulder press | 27 | 99 (83 / 16) | 10/15 | 9/16 | 4/4 | 0.613 |
> | Bench press | 39 | 82 (66 / 16) | no faults | 1/16 | 0/10 | — |
>
> Three exercises became measurable for the first time because their missing repetitions were scored. Bench press has no labelled fault repetitions, so its detection is undefined and only its held-out false alarms are reported. Hammer curl flagged 12 of 36 held-out correct repetitions, and shoulder press flagged 9 of 16 held-out correct repetitions and all 4 control repetitions; both are measured failures, and the app marks them experimental. Squat remains weak at 2 of 8 faults. Push up improved most: accepting side views raised it from 169 to 295 repetitions and cut held-out false alarms from 13 of 24 to 2 of 28, with detection unchanged at 4 of 4.
>
> Earlier uniform gates are kept as sensitivity evidence. The wide gate reached at least 30 videos for every exercise but lowered detection to 9 of 15 for lat pulldown and 9 of 16 for barbell curl, and the strict gate flagged every lat pulldown control repetition. More videos did not compensate for poorer viewpoints, except where the viewpoint itself was the limit, as for push up.

---

## 9. §5.4 Comparison with Baseline (line 1607)

**Old**

> This baseline is the camera floor of 10 of 21.

**New**

> This baseline is the camera floor of 14 of 36.

---

## 10. Table 5.9, objective 2 evidence (line 1658)

**Old**

> Lat pulldown flagged 10 of 11 faults, above the camera floor of 10 of 21. Barbell curl flagged 8 of 11, not significant.

**New**

> Lat pulldown flagged 10 of 11 faults, above the camera floor of 14 of 36. Barbell curl flagged 8 of 11, not significant.

---

## 11. §5.5 third finding (line 1713)

**Old**

> Third, the camera floor of about 48% shows that part of what the form model detects is a difference in recording conditions, not a difference in form. This is a property of the dataset, where correct and incorrect videos come from different cameras, and it limits how far the detection results can be trusted. The larger video pool points the same way: with the strict gate it flagged every lat pulldown control repetition, and with a wider gate detection fell.

**New**

> Third, the camera floor of about 39% shows that part of what the form model detects is a difference in recording conditions, not a difference in form. This is a property of the dataset, where correct and incorrect videos come from different cameras, and it limits how far the detection results can be trusted. The larger pool helped only where the camera view was the limit: accepting side views for push up cut its held-out false alarms, while a uniform wider gate lowered detection and a uniform strict gate flagged every lat pulldown control repetition.

---

## 12. §5.6 Limitations (line 1739)

**Old**

> Camera confound. Correct and incorrect repetitions come from different cameras, and 10 of 21 control repetitions are flagged because of this difference alone.

**New**

> Camera confound. Correct and incorrect repetitions come from different cameras, and 14 of 36 control repetitions are flagged because of this difference alone.

---

## 13. Chapter 7 summary bullets (lines 2245 and 2249)

**Old (lat pulldown bullet)**

> This is clearly above the camera floor, and the difference is significant (p = 0.046 after correction).

**New**

> This is clearly above the camera floor, and the difference is significant (p = 0.009 after correction).

**Old (camera bullet)**

> About 48% of control repetitions (10 of 21) were flagged even though their fault cannot be measured.

**New**

> About 39% of control repetitions (14 of 36) were flagged even though their fault cannot be measured.

---

## 14. Chapter 7 "more videos" bullet (lines 2256–2259)

**Old**

> More videos did not beat better viewpoints. Repeating the study on a larger pool of 576 videos did not improve the results. With wider quality checks, detection dropped, and with strict checks, every lat pulldown control repetition was flagged.

**New**

> More videos helped only where viewpoints were the limit. Accepting side views for push up raised its coverage and cut held-out false alarms, but a uniform wider gate lowered detection and a uniform strict gate flagged every lat pulldown control repetition.

---

## 15. §8.3 Limitations — scope (line 2301)

**Old**

> Scope: the system handles one person at a time, the user has to select the exercise, and the main results cover only two exercises.

**New**

> Scope: the system handles one person at a time, the user has to select the exercise, and the headline results cover two exercises, with the other seven reported as counts.

---

## Reproducibility

- Regenerate the counts and tables: `python code/level2_metrics.py` from the
  project root, then read `work/eval_metrics/level2.md`.
- Fisher exact tests are two-sided on
  `[[faults flagged, faults not flagged], [controls flagged, controls not flagged]]`:
  - lat pulldown: `[[10, 1], [14, 22]]` → p = 0.0044; ×2 = 0.0088.
  - barbell curl: `[[8, 3], [14, 22]]` → p = 0.0832; ×2 = 0.1665.
- Pooled control Wilson interval for 14/36: **[0.248, 0.551]**.
- Per-exercise controls: lat 3/6, pull up 6/12, deadlift 1/3, shoulder press
  4/4, bench press 0/10, push up 0/1. The pooled floor is heterogeneous, and
  the p-values do depend on pooling. This is the same pooled-floor method the
  thesis already used; the per-exercise breakdown is given so a reader can
  check it rather than trust a single rate.
- AUC values are the `auc_good_vs_bad` column of `work/form_model/summary.csv`.

## Not edited on purpose

- `work/eval_metrics/binary_verdict_analysis.md` and every feedback/rater
  number: these come from the returned forms, not from this model run.
- Runtime and VLM latency figures in Table 5.8: separate benchmark.
- `code/stage5_vlm_benchmark.py` still lists "russian twist" internally; it is
  not part of the shipped nine-exercise path and was left untouched.
