# Defense standout claims

- Do not claim the highest accuracy.
- Published papers quote 91.47%, 92.5%/95.0%, 75.52% and 98.4% on different tasks, sensors, views and labels.
- A direct numeric comparison is not valid.
- Our standout is the evidence discipline and the grounded feedback loop.

## Claim 1 — Control-aware detection, not just accuracy

- We measured the camera/source floor with not-measurable controls: 14/36 (39%).
- Lat pulldown detection: 10/11 faults with 1/6 held-good flags.
- Lat pulldown F1: 20/22 = 0.909 [95% Wilson-style 0.722, 0.975].
- Barbell curl F1: 16/22 = 0.727 [95% Wilson-style 0.518, 0.868].
- Pooled micro F1: 36/44 = 0.818 [95% Wilson-style 0.680, 0.905].
- Macro F1: mean of 0.909 and 0.727 = 0.818, point only.
- Fisher p = 0.004 for lat pulldown; p = 0.009 after two-comparison correction.
- Curl is reported as 8/11 with p = 0.083 and corrected p = 0.167; it is not claimed as significant.
- Every rate is shown with its count, and deadlift/pull-up stay counts-only.
- Defense line: "We did not hide the camera effect. We measured it, corrected for it, and stated where detection is validated."

## Claim 2 — Validator-grounded VLM feedback

- The VLM never judges form by itself.
- It receives one masked-frame peak image, a skeleton overlay and numeric detector verdicts.
- A rule-based validator rejects invented or contradictory replies.
- Validator audit: 108/114 replies rejected; 85 rejected for NUMERIC.
- One retry is allowed; a second rejection triggers a deterministic fallback.
- Final rating package: 18 Qwen texts and 3 deterministic fallbacks.
- Qwen recognition: 44.7% on the 22-label model-selection test; LLaVA: 6.1%.
- Qwen feedback latency: 5.89 s mean; 7.76 s p95.
- Blind rating: 21 items, 2 raters.
- Both raters accepted feedback on 12/16 flagged faults.
- Exact agreement: 13/21; Cohen's kappa = -0.050; we report this honestly.
- Defense line: "We made the language model useful by constraining it to measurements, not by trusting it."

## Supporting foundation

- Pose benchmark on COCO val2017 at 640 px.
- YOLO26n: P 0.841, R 0.782, F1 0.811, mAP@0.5 0.830, mAP@0.5:0.95 0.569, 3.68 M params.
- YOLO11n: P 0.849, R 0.761, F1 0.803, mAP@0.5 0.808, mAP@0.5:0.95 0.503, 2.87 M params.
- YOLO26n repetition counts agree with YOLOv11m on 91.5% of videos; YOLO11n agrees on 82.1%.
- Pose runtime: 22.2 ms/frame.
- UI supports exactly nine exercises; the 22-label Qwen test was model selection only.

## Do not say

- "We beat other papers' accuracy."
- "Our system is 98% accurate."
- "The VLM understands form by itself."
- "10/11 means 91% general system accuracy."
- "All nine exercises are equally validated."
- "Cohen's kappa shows strong agreement."
- "The larger F1 alone proves clinical usefulness."

## Best two-sentence answer

- "Our contribution is an end-to-end form-feedback pipeline that measures its own camera/source floor and separates validated detection from weak cases."
- "The language layer is grounded: the VLM sees masked frames and numeric verdicts, and a validator rejects unsupported feedback before the user sees it."
