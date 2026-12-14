"""
stage5_vlm_benchmark.py
Compare Qwen2-VL and LLaVA on your own data, and pick one with evidence.

What is measured
----------------
1. Exercise recognition accuracy against the folder label, which is real
   ground truth you already have. 22 way classification.
2. Latency per call on Colab free tier, which is the number that justifies
   the whole trigger based design in Chapter 3.
3. Corrective feedback text, saved verbatim so your two certified
   instructors can score it later on the same 0 to 4 scale they already used.

What is NOT measured, on purpose
--------------------------------
Form quality accuracy. The dataset has no form labels, so there is nothing
to score against. Having a VLM invent form labels and then evaluating form
with a VLM is circular, and a committee will say so. Form quality is
validated in the next phase against your own recorded incorrect-form videos.

Output   : work/vlm/<model>/<video_id>__rep<k>.json  (+ .done markers)
           work/vlm/results_<model>.csv, work/vlm/comparison.md
Resumable: yes, per model per repetition. Kill it any time and re-run.

Usage
-----
python stage5_vlm_benchmark.py --model qwen          # run one model
python stage5_vlm_benchmark.py --model llava
python stage5_vlm_benchmark.py --score               # aggregate, no GPU needed
"""

from __future__ import annotations

import argparse
import gc
import json
import time
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

import thesis_common as tc

EXERCISE_CLASSES = [
    "barbell biceps curl", "bench press", "chest fly machine", "deadlift",
    "decline bench press", "hammer curl", "hip thrust", "incline bench press",
    "lat pulldown", "lateral raise", "leg extension", "leg raises", "plank",
    "pull up", "push-up", "romanian deadlift", "russian twist",
    "shoulder press", "squat", "t bar row", "tricep pushdown", "tricep dips",
]

MODELS = {
    "qwen": "Qwen/Qwen2-VL-7B-Instruct",
    "llava": "llava-hf/llava-1.5-7b-hf",
}

CLASSIFY_PROMPT = (
    "You are looking at a single frame from a gym exercise video, with a "
    "detected body skeleton drawn on top. Identify which exercise is being "
    "performed. Choose exactly one option from this list and reply with that "
    "option only, no explanation:\n" + "\n".join(EXERCISE_CLASSES)
)

FEEDBACK_PROMPT_TEMPLATE = (
    "You are a precise strength coach talking directly to the athlete. "
    "The image shows the athlete at the peak of the repetition with "
    "the detected skeleton drawn on top. Measured values for this repetition:"
    "\n\n{context}\n\n"
    "In no more than three short sentences, speak to the athlete as 'you'. "
    "Read the line 'Metrics outside the reference range'. If it names a "
    "measurement, name the most important one and give one specific, kind "
    "correction using 'please' that they can apply on the next repetition. If "
    "it says 'none', you MUST say the form matched correct technique and you "
    "must not ask for a correction. Correct the form; do not praise effort or "
    "add encouragement. Do not invent measurements that are not given above. "
    "Never refer to the athlete in the third person."
)


# --------------------------------------------------------------------------
# Model wrappers
# --------------------------------------------------------------------------


class VLMRunner:
    """Loads one model in 4 bit and answers image plus text prompts."""

    def __init__(self, key: str, max_new_tokens: int = 96):
        self.key = key
        self.model_id = MODELS[key]
        self.max_new_tokens = max_new_tokens
        self.model = None
        self.processor = None

    def load(self) -> None:
        import torch
        from transformers import AutoProcessor, BitsAndBytesConfig

        quant = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
        )
        print(f"Loading {self.model_id} in 4 bit ...")

        if self.key == "qwen":
            from transformers import Qwen2VLForConditionalGeneration
            self.model = Qwen2VLForConditionalGeneration.from_pretrained(
                self.model_id, quantization_config=quant, device_map="auto",
                torch_dtype=torch.float16,
            )
            self.processor = AutoProcessor.from_pretrained(
                self.model_id, min_pixels=256 * 28 * 28, max_pixels=1024 * 28 * 28
            )
        else:
            from transformers import LlavaForConditionalGeneration
            self.model = LlavaForConditionalGeneration.from_pretrained(
                self.model_id, quantization_config=quant, device_map="auto",
                torch_dtype=torch.float16,
            )
            self.processor = AutoProcessor.from_pretrained(self.model_id)

        self.model.eval()
        print("Loaded.")

    def ask(self, image_path: Path, prompt: str) -> Dict:
        import torch
        from PIL import Image

        image = Image.open(image_path).convert("RGB")
        t0 = time.time()

        if self.key == "qwen":
            messages = [{"role": "user", "content": [
                {"type": "image"}, {"type": "text", "text": prompt}]}]
            text = self.processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True)
            inputs = self.processor(text=[text], images=[image], return_tensors="pt")
        else:
            text = f"USER: <image>\n{prompt} ASSISTANT:"
            inputs = self.processor(text=text, images=image, return_tensors="pt")

        inputs = {k: (v.to(self.model.device) if hasattr(v, "to") else v)
                  for k, v in inputs.items()}

        with torch.inference_mode():
            out = self.model.generate(**inputs, max_new_tokens=self.max_new_tokens,
                                      do_sample=False)

        in_len = inputs["input_ids"].shape[1]
        answer = self.processor.batch_decode(
            out[:, in_len:], skip_special_tokens=True)[0].strip()
        return {"text": answer, "latency_s": round(time.time() - t0, 3)}

    def unload(self) -> None:
        import torch
        self.model = None
        self.processor = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


# --------------------------------------------------------------------------
# Parsing and scoring
# --------------------------------------------------------------------------


def parse_class(answer: str) -> Optional[str]:
    """Map free text back onto one of the 22 classes. Longest match wins."""
    a = " " + answer.lower().replace("_", " ").replace("-", " ").strip() + " "
    hits = [c for c in EXERCISE_CLASSES
            if c.lower().replace("-", " ") in a]
    return max(hits, key=len) if hits else None


def item_path(model_key: str, video_id: str, rep_index: int) -> Path:
    return tc.vlm_dir() / model_key / f"{video_id}__rep{rep_index}.json"


def collect_items() -> List[Dict]:
    items = []
    for ctx_file in sorted(tc.frames_dir().rglob("context.json")):
        if not tc.is_done(ctx_file):
            continue
        ctx = json.loads(ctx_file.read_text())
        for e in ctx["entries"]:
            items.append({
                "video_id": ctx["video_id"],
                "exercise": ctx["exercise"],
                "true_label": ctx["exercise_label"],
                "rep_index": e["rep_index"],
                "overlay": ctx_file.parent / e["overlay"],
                "raw": ctx_file.parent / e["raw"],
                "context": e["context"],
            })
    return items


def run_model(model_key: str, max_items: Optional[int], redo: bool) -> None:
    items = collect_items()
    if not items:
        print("No prepared frames found. Run stage 4 first.")
        return

    pending = [it for it in items
               if redo or not tc.is_done(item_path(model_key, it["video_id"], it["rep_index"]))]
    print(f"{len(items)} items total, {len(pending)} pending for '{model_key}'.")
    if not pending:
        return
    if max_items:
        pending = pending[:max_items]

    runner = VLMRunner(model_key)
    runner.load()

    for i, it in enumerate(pending, 1):
        out_p = item_path(model_key, it["video_id"], it["rep_index"])
        out_p.parent.mkdir(parents=True, exist_ok=True)
        if redo:
            tc.clear_done(out_p)
        tag = f"{it['video_id']}#rep{it['rep_index']}"
        try:
            with tc.heartbeat(f"stage5_{model_key}", tag):
                cls = runner.ask(it["overlay"], CLASSIFY_PROMPT)
                fb = runner.ask(
                    it["overlay"],
                    FEEDBACK_PROMPT_TEMPLATE.format(context=it["context"]),
                )
                record = {
                    "model": model_key,
                    "model_id": MODELS[model_key],
                    "video_id": it["video_id"],
                    "rep_index": it["rep_index"],
                    "true_label": it["true_label"],
                    "classify_raw": cls["text"],
                    "classify_parsed": parse_class(cls["text"]),
                    "classify_latency_s": cls["latency_s"],
                    "feedback_text": fb["text"],
                    "feedback_latency_s": fb["latency_s"],
                    "context_given": it["context"],
                }
                tmp = out_p.with_suffix(".json.partial")
                tmp.write_text(json.dumps(record, indent=2))
                tmp.replace(out_p)
                tc.mark_done(out_p, {"video_id": it["video_id"], "rep": it["rep_index"]})

            ok = "OK " if record["classify_parsed"] == record["true_label"] else "MISS"
            print(f"[{i}/{len(pending)}] {ok} {tag}  "
                  f"pred={record['classify_parsed']}  "
                  f"true={record['true_label']}  "
                  f"{cls['latency_s'] + fb['latency_s']:.1f}s")
        except KeyboardInterrupt:
            print("\nInterrupted. Everything finished so far is on Drive.")
            break
        except Exception as e:
            print(f"  [FAIL] {tag}: {type(e).__name__}: {e}")
            continue

    runner.unload()


def score() -> None:
    """Aggregate whatever is on disk. Safe to run mid-benchmark."""
    summaries = []
    for model_key in MODELS:
        rows = []
        for p in sorted((tc.vlm_dir() / model_key).glob("*.json")):
            if p.name.endswith(".partial") or not tc.is_done(p):
                continue
            try:
                rows.append(json.loads(p.read_text()))
            except Exception:
                continue
        if not rows:
            continue
        df = pd.DataFrame(rows)
        df["correct"] = df["classify_parsed"] == df["true_label"]
        df["total_latency_s"] = df["classify_latency_s"] + df["feedback_latency_s"]
        df.to_csv(tc.vlm_dir() / f"results_{model_key}.csv", index=False)

        summaries.append({
            "model": model_key,
            "model_id": MODELS[model_key],
            "n_items": len(df),
            "accuracy": round(float(df["correct"].mean()), 4),
            "unparsed_replies": int(df["classify_parsed"].isna().sum()),
            "classify_latency_mean_s": round(float(df["classify_latency_s"].mean()), 2),
            "feedback_latency_mean_s": round(float(df["feedback_latency_s"].mean()), 2),
            "feedback_latency_p95_s": round(float(np.percentile(df["feedback_latency_s"], 95)), 2),
            "mean_feedback_words": round(float(df["feedback_text"].str.split().str.len().mean()), 1),
        })

    if not summaries:
        print("Nothing scored yet.")
        return

    s = pd.DataFrame(summaries)
    print(s.to_string(index=False))

    lines = ["# VLM selection benchmark", "",
             "Both candidate models were run on identical inputs: the skeleton "
             "overlay frame at a repetition peak, plus the measured angle "
             "context, which is exactly what the deployed trigger sends.", "",
             "| Model | n | Exercise accuracy | Unparsed | Classify latency (s) | "
             "Feedback latency mean / p95 (s) | Mean feedback length (words) |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for r in summaries:
        lines.append(
            f"| {r['model_id']} | {r['n_items']} | {r['accuracy'] * 100:.1f}% | "
            f"{r['unparsed_replies']} | {r['classify_latency_mean_s']} | "
            f"{r['feedback_latency_mean_s']} / {r['feedback_latency_p95_s']} | "
            f"{r['mean_feedback_words']} |")
    lines += ["", "Ground truth for accuracy is the dataset's own exercise class "
                  "folder. Feedback text is stored verbatim in results_<model>.csv "
                  "for expert scoring on the 0 to 4 criteria already used with the "
                  "two certified instructors.",
              "", "Latency was measured on the Colab free tier T4 with both models "
                  "quantised to 4 bit. These are the numbers that justify calling "
                  "the model only on a trigger rather than every frame."]
    (tc.vlm_dir() / "comparison.md").write_text("\n".join(lines))
    print(f"\nWritten to {tc.vlm_dir() / 'comparison.md'}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=list(MODELS), default=None)
    ap.add_argument("--max-items", type=int, default=None)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--score", action="store_true")
    args = ap.parse_args()

    tc.ensure_dirs()
    if args.model:
        run_model(args.model, args.max_items, args.redo)
    score()


if __name__ == "__main__":
    main()