"""
validator.py
The permanent fix for VLM output drift.

Three prompt iterations each failed differently: fabricated measurements,
over-suppression, then verdict contradiction, then fabrication again. A prompt
is a request. This is enforcement.

The validator reads the model's reply together with the context that was sent,
and rejects any reply that breaks the contract:

  NUMERIC          any number in the reply. Numbers come from the
                   biomechanical layer, never from the language model.
  CONTRADICTION    a fault verdict attached to a metric the context marked as
                   within range. This is the dangerous one: fluent, confident,
                   and directly opposed to the measurement.
  UNSEEN           claims about fingers, palms, grip width or feet. COCO-17 has
                   no hand or foot detail beyond ankles, so these are priors,
                   not observations.
  INVENTED_FAULT   a fault verdict when the context flagged nothing at all.
  EMPTY            an unusably short reply.

On rejection: the exact violated rules are fed back into the retry prompt, so
the second attempt is a repair round rather than a blind repeat. If it still
fails, fall back to a template built directly from the flagged metrics. Worst
case becomes bland, never wrong, which is the correct failure mode for injury
prevention advice.

The rejection rate is itself a reportable metric.

Usage
-----
python validator.py --self-test
python validator.py --audit                # score an existing results CSV

In stage5:
    from validator import validate, fallback_feedback
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

# A number in any form: 88.9, 180, one hundred is not caught and does not need
# to be, since models write digits. Excludes the list markers "1." and "2.".
NUM_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?!\s*[.)]\s)(?![\w])")

FAULT_WORDS = [
    "above", "below", "outside", "exceeds", "too high", "too low",
    "higher than", "lower than", "greater than", "less than",
    "excessive", "insufficient", "slight", "slightly", "beyond",
    "more than ideal", "not ideal",
]

# Body detail the COCO-17 skeleton cannot support.
UNSEEN_TERMS = [
    "finger", "fingers", "palm", "palms", "knuckle", "thumb",
    "grip width", "hand position", "toes", "heel", "heels",
    "shoulder-width apart", "shoulder width apart",
]

METRIC_PHRASES = {
    "rom_deg": ["range of motion", "rom"],
    "peak_flexion_deg": ["deepest flexion", "peak flexion", "flexion angle"],
    "peak_extension_deg": ["fullest extension", "peak extension", "extension angle"],
    "trunk_lean_mean_deg": ["mean trunk lean", "trunk lean"],
    "trunk_lean_max_deg": ["maximum trunk lean", "max trunk lean"],
    "trunk_lean_range_deg": ["trunk movement during the rep", "trunk movement"],
    "shoulder_swing_range_deg": ["shoulder swing"],
    "duration_s": ["repetition duration"],
    "tempo_ratio": ["lift to lower tempo ratio", "tempo ratio"],
    "peak_velocity_dps": ["peak joint speed", "joint speed"],
}

MIN_WORDS = 6


@dataclass
class Result:
    ok: bool
    violations: List[str] = field(default_factory=list)
    detail: Dict[str, List[str]] = field(default_factory=dict)

    def as_dict(self) -> Dict:
        return {"ok": self.ok, "violations": self.violations, "detail": self.detail}


def parse_context(context: str) -> Dict[str, str]:
    """
    Read the context string stage 4 built and recover, per metric, whether it
    was reported as within range or flagged.
    """
    state: Dict[str, str] = {}
    lowered = context.lower()
    for key, phrases in METRIC_PHRASES.items():
        for phrase in phrases:
            idx = lowered.find(phrase)
            if idx == -1:
                continue
            window = lowered[idx: idx + 160]
            # Take the FIRST status after this metric's phrase. A later metric
            # can sit inside the same window, and its verdict must not leak
            # backwards into this one.
            hits = [(pos, verdict) for pos, verdict in (
                (window.find("above the reference"), "above"),
                (window.find("below the reference"), "below"),
                (window.find("within the reference"), "within"),
            ) if pos >= 0]
            if hits:
                state[key] = min(hits)[1]
            break
    return state


def flagged_metrics(context: str) -> List[str]:
    return [k for k, v in parse_context(context).items() if v in ("above", "below")]


def validate(feedback: str, context: str) -> Result:
    text = (feedback or "").strip()
    low = text.lower()
    violations: List[str] = []
    detail: Dict[str, List[str]] = {}

    if len(text.split()) < MIN_WORDS:
        violations.append("EMPTY")

    nums = NUM_RE.findall(text)
    if nums:
        violations.append("NUMERIC")
        detail["NUMERIC"] = nums

    terms = [t for t in UNSEEN_TERMS if t in low]
    if terms:
        violations.append("UNSEEN")
        detail["UNSEEN"] = terms

    state = parse_context(context)
    flagged = [k for k, v in state.items() if v in ("above", "below")]

    contradictions = []
    for key, verdict in state.items():
        if verdict != "within":
            continue
        for phrase in METRIC_PHRASES[key]:
            idx = low.find(phrase)
            if idx == -1:
                continue
            window = low[max(0, idx - 60): idx + 140]
            hit = [w for w in FAULT_WORDS if w in window]
            if hit:
                contradictions.append(f"{key}: {hit[0]}")
            break
    if contradictions:
        violations.append("CONTRADICTION")
        detail["CONTRADICTION"] = contradictions

    if not flagged and not contradictions:
        # No metric was flagged, yet the reply asserts a fault anyway.
        strong = [w for w in ("above", "below", "outside", "exceeds",
                              "too high", "too low") if w in low]
        if strong:
            violations.append("INVENTED_FAULT")
            detail["INVENTED_FAULT"] = strong

    return Result(ok=not violations, violations=violations, detail=detail)


PRETTY = {
    "rom_deg": "range of motion",
    "peak_flexion_deg": "depth of flexion",
    "peak_extension_deg": "extension at the top",
    "trunk_lean_mean_deg": "trunk lean",
    "trunk_lean_max_deg": "peak trunk lean",
    "shoulder_swing_range_deg": "shoulder swing",
}

ADVICE = {
    "rom_deg": "take the movement through its full path before reversing",
    "peak_flexion_deg": "control the bottom of the movement rather than cutting it short",
    "peak_extension_deg": "finish the top of the movement fully",
    "trunk_lean_mean_deg": "keep your torso more upright and your core braced",
    "trunk_lean_max_deg": "avoid rocking your torso to move the weight",
    "shoulder_swing_range_deg": "keep your upper arm still and let the target joint do the work",
}


def fallback_feedback(context: str) -> str:
    """
    Deterministic reply assembled from the measurements alone. Used when the
    model's output fails validation twice. Dull, but it cannot be wrong.
    """
    state = parse_context(context)
    flagged = [k for k, v in state.items() if v in ("above", "below")]
    if not flagged:
        return ("Your measured form is within the reference range for this "
                "repetition. Keep the same control on the next one.")
    first = flagged[0]
    names = ", ".join(PRETTY.get(k, k) for k in flagged)
    return (f"Your {names} fell outside the reference range on this repetition. "
            f"On the next one, {ADVICE.get(first, 'focus on controlled movement')}.")


VIOLATION_ADVICE = {
    "NUMERIC": "Do not write any numbers. Every measurement is already in the context.",
    "CONTRADICTION": "Do not call a metric faulty when the context marks it within range.",
    "UNSEEN": "Do not mention fingers, palms, grip width or feet; the skeleton cannot see them.",
    "INVENTED_FAULT": "If no metric is flagged, say the form is within range instead of inventing a fault.",
    "EMPTY": "Write at least six words and give one specific correction.",
}


def repair_prompt(prompt: str, res: Result) -> str:
    """
    Second-round prompt: name the rules the first reply broke. Only the rule
    codes are echoed, never the rejected text or its fabricated numbers, so the
    repair cannot copy the error back into the answer.
    """
    codes = ", ".join(res.violations)
    advice = " ".join(VIOLATION_ADVICE.get(v, "Follow the context exactly.")
                      for v in res.violations)
    return (f"{prompt}\n\nYour previous reply was rejected by the form validator "
            f"({codes}). {advice} Describe the measured form again, correcting "
            "only what was rejected.")


def generate_validated(ask_fn, image_path, prompt: str, context: str,
                       max_attempts: int = 2) -> Dict:
    """
    Wrap a VLM call. `ask_fn(image_path, prompt)` must return {"text", "latency_s"}.
    A rejected reply is followed by a repair round that names its violations.
    Returns the accepted text plus the audit trail.
    """
    attempts = []
    current_prompt = prompt
    for _ in range(max_attempts):
        out = ask_fn(image_path, current_prompt)
        res = validate(out["text"], context)
        attempts.append({"text": out["text"], "latency_s": out.get("latency_s"),
                         "repair_round": current_prompt != prompt,
                         **res.as_dict()})
        if res.ok:
            return {"feedback": out["text"], "source": "model",
                    "n_attempts": len(attempts), "attempts": attempts}
        current_prompt = repair_prompt(prompt, res)
    return {"feedback": fallback_feedback(context), "source": "fallback",
            "n_attempts": len(attempts), "attempts": attempts}


# --------------------------------------------------------------------------


def self_test() -> None:
    ctx_clean = ("Exercise: barbell biceps curl. Repetition 3, side analysed: left. "
                 "Range of motion: 110.2 deg, within the reference range of 102.7 to 116.6. "
                 "Mean trunk lean from vertical: 3.1 deg, within the reference range of 1.2 to 8.4. "
                 "Shoulder swing: 5.0 deg, within the reference range of 0.0 to 12.0. "
                 "Metrics outside the reference range: none.")
    ctx_flag = ("Exercise: t bar row. Repetition 2, side analysed: right. "
                "Mean trunk lean from vertical: 41.2 deg, ABOVE the reference range of 10.0 to 33.0. "
                "Range of motion: 88.0 deg, within the reference range of 70.0 to 95.0. "
                "Metrics outside the reference range: Mean trunk lean from vertical.")

    cases = [
        ("clean within-range reply", ctx_clean,
         "Your measured form is within the reference range. You are fully in "
         "frame and the body looks symmetric left to right.", []),
        ("fabricated number", ctx_clean,
         "The repetition is within range with a peak flexion of 88.9 degrees "
         "and a maximum extension of 180 degrees.", ["NUMERIC"]),
        ("contradicts a within-range metric", ctx_clean,
         "Your form is within the reference range. However your shoulder swing "
         "is slightly higher than the reference range.",
         ["CONTRADICTION"]),
        ("claims unseen body detail", ctx_clean,
         "Your grip looks correct with your palms facing up and your fingers "
         "spread evenly across the bar.", ["UNSEEN"]),
        ("correct handling of a flagged metric", ctx_flag,
         "Your mean trunk lean is above the reference range, so focus on a more "
         "upright posture. You appear fully in frame with no obstruction.", []),
        ("too short", ctx_clean, "Looks good!", ["EMPTY"]),
    ]

    failures = 0
    for label, ctx, text, expected in cases:
        res = validate(text, ctx)
        got = sorted(res.violations)
        want = sorted(expected)
        status = "pass" if got == want else "FAIL"
        if status == "FAIL":
            failures += 1
        print(f"[{status}] {label:<38} expected={want} got={got}")

    print("\nFallback samples")
    print(" clean:", fallback_feedback(ctx_clean))
    print(" flagged:", fallback_feedback(ctx_flag))

    seen_prompts: List[str] = []

    def fake_ask(_image, prompt):
        seen_prompts.append(prompt)
        text = ("It looks fine, with a flexion of 88.9 degrees." if len(seen_prompts) == 1
                else "Your measured form is steady. Keep the same control next time.")
        return {"text": text, "latency_s": 0.0}

    wrapped = generate_validated(fake_ask, "frame.jpg", "Review this rep.", ctx_clean)
    repaired = len(seen_prompts) == 2 and "NUMERIC" in seen_prompts[1] \
        and wrapped["source"] == "model" and wrapped["attempts"][1]["repair_round"]
    print(f"[{'pass' if repaired else 'FAIL'}] repair round names the violation "
          f"and accepts the corrected reply")
    if not repaired:
        failures += 1

    if failures:
        raise SystemExit(f"\n{failures} validator self test(s) failed.")
    print("\nAll validator self tests passed.")


def audit(csv_path: Path) -> None:
    import pandas as pd

    df = pd.read_csv(csv_path)
    rows = []
    for _, r in df.iterrows():
        res = validate(str(r.get("feedback_text", "")), str(r.get("context_given", "")))
        rows.append({"video_id": r.get("video_id"), "rep_index": r.get("rep_index"),
                     "ok": res.ok, "violations": ",".join(res.violations)})
    out = pd.DataFrame(rows)
    n = len(out)
    print(f"Audited {n} replies from {csv_path.name}")
    print(f"  passed          {int(out['ok'].sum())}  ({out['ok'].mean() * 100:.1f}%)")
    print(f"  rejection rate  {(1 - out['ok'].mean()) * 100:.1f}%\n")
    counts: Dict[str, int] = {}
    for v in out["violations"]:
        for tok in [t for t in str(v).split(",") if t]:
            counts[tok] = counts.get(tok, 0) + 1
    for k, c in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {k:<16} {c}  ({c / n * 100:.1f}%)")
    dest = csv_path.with_name(csv_path.stem + "_audit.csv")
    out.to_csv(dest, index=False)
    print(f"\nPer item results written to {dest}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--audit", default=None, help="path to a results_<model>.csv")
    args = ap.parse_args()

    if args.self_test:
        self_test()
    elif args.audit:
        audit(Path(args.audit))
    else:
        ap.print_help()


if __name__ == "__main__":
    main()