# Text-to-video prompt: FORMA full pipeline

Copy everything below into a text-to-video generator.

```text
Create a 60-second, 16:9 thesis-defense explainer video showing the full FORMA pipeline from camera input to final corrective feedback.

STYLE
- Minimalist, bold, research-grade, high contrast.
- Background: warm off-white #F7F5F0.
- Ink: near-black #101010.
- Accent: electric lime #C7FF4A.
- Status colors only: green = clean, red = fix/flagged, grey = unknown.
- Flat vector diagrams, thin grid lines, generous whitespace, tabular numerals.
- No stock photos, no unblurred faces, no gradients, no clip art, no fake data, no percentages for deadlift or pull up, no warning badges.
- Use short labels only; do not render long paragraphs.

SCENE 1 — 0–5 s — INPUT
- Show a phone camera recording a gym exercise.
- Phone label: "LIVE CAMERA · facingMode: user".
- Small grid appears with exactly nine exercise icons and short labels: curl, bench, deadlift, hammer, lat, pull up, push up, shoulder, squat.
- Caption: "EXACTLY NINE EXERCISES".

SCENE 2 — 5–11 s — PRIVACY FIRST
- Face area becomes a clean pixelated mask before any frame leaves the phone.
- A skeleton overlay remains visible on the body.
- Caption: "FACE MASKED · SKELETON KEPT".
- Small lock icon.
- Caption: "NO MEDICAL CLAIMS".

SCENE 3 — 11–18 s — POSE ESTIMATION
- Frame flows into a GPU service box.
- Label: "NO ML IN BROWSER · GPU SERVICE".
- Show YOLO26n Pose keypoints appearing one by one.
- Data overlay: "YOLO26n · F1 0.811 · mAP@0.5:0.95 0.569 · 22.2 ms/frame".
- Secondary overlay: "YOLO11n 0.503 → YOLO26n 0.569" as a rising bar, not a percentage claim.

SCENE 4 — 18–25 s — METRICS AND QUALITY GATE
- Keypoints animate into arcs and bars.
- Labels: "ROM", "joint angles", "trunk lean", "shoulder swing", "duration", "tempo", "peak velocity".
- A gate slider appears.
- Label: "CONF ≥ 0.55 · FRONTALITY 0.30–1.40 · PUSH-UP 0.00–1.40".
- Clean frames pass in green; unclear frames stop in grey.

SCENE 5 — 25–33 s — ONE-CLASS FORM MODEL
- Good repetitions form a tight green cluster.
- Bad repetitions appear only on the evaluation side, never inside the fitted cluster.
- Labels: "FIT ON GOOD ONLY", "BAD = EVALUATION ONLY", "80:20 SPLIT BY VIDEO", "SEED 42".
- Three model names appear briefly: "Mahalanobis · one-class SVM · isolation forest".
- Show a real validated medoid reference panel; if none exists, the panel must say "NONE EXISTS".
- No mock skeleton.

SCENE 6 — 33–40 s — DETECTION OUTPUT
- Repetition counter ticks up.
- One clean repetition turns green with label "CLEAN".
- One faulty repetition turns red with label "FIX / FLAGGED".
- Unknown frames stay grey with label "UNKNOWN".
- Data overlay: "lat 10/11 detection · 1/6 held-good flagged"; "curl 8/11 detection · 3/26 held-good flagged".
- Do not convert 8/11 or 10/11 to percentages.

SCENE 7 — 40–49 s — GROUNDED VLM FEEDBACK
- Only a flagged repetition opens the feedback branch.
- Show three inputs stacking into a card: masked peak frame, skeleton overlay, numeric detector verdicts.
- Card enters Qwen2-VL.
- Label: "Qwen2-VL-7B".
- Validator gate appears.
- Rejection chips fly away: "NUMERIC", "CONTRADICTS VERDICT", "UNSEEN DETAIL", "FAULT WHEN NONE FLAGGED", "TOO SHORT".
- Audit overlay: "108/114 rejected · 85 NUMERIC".
- One retry icon; then deterministic fallback icon.
- Final feedback bubble: "Reduce trunk lean as you pull."
- Caption: "SECOND PERSON · ONE CORRECTION · NO INVENTED DETAILS".

SCENE 8 — 49–55 s — HOSTED SYSTEM
- Browser box labeled "Vercel frontend" sends through "/api".
- Arrow reaches GPU service box labeled "pose · scoring · VLM".
- WebSocket path animates back to the live screen.
- Caption: "SAME-ORIGIN /api · NO BROWSER ML".
- Result screen shows rep count, green/red status markers, skeleton compare and one corrective line.

SCENE 9 — 55–60 s — EVIDENCE CLOSE
- Clean final dashboard.
- Data overlays appear one by one:
  - "POOLED CONTROL FLOOR: 14/36 (39%)"
  - "POOLED MICRO F1: 0.818"
  - "LAT F1: 0.909 · p = 0.004 · corrected p = 0.009"
  - "QWEN 44.7% vs LLaVA 6.1% · feedback 5.89 s mean, 7.76 s p95"
  - "BLIND RATING: 12/16 flagged faults accepted by both raters"
- Final line: "DETECTION IS VALIDATED; ATTRIBUTION IS NOT."
- End card: "FORMA — nine exercises, one grounded feedback loop."

NEGATIVE PROMPT
- No russian_twist.
- No experimental badge or warning caveat.
- No percentages for deadlift or pull up.
- No fake skeleton fallback.
- No unblurred faces.
- No medical diagnosis language.
- No "98% accurate" or other invented accuracy claims.
- No long paragraphs.
- No busy background.
```
