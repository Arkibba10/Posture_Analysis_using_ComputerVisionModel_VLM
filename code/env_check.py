"""
env_check.py
Verify the lab PC is set up correctly and report what will actually fit.

Run this first, and run it again after every install step.
    python env_check.py
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys

OK, WARN, BAD = "[ OK ]", "[WARN]", "[FAIL]"


def line(status: str, label: str, detail: str = "") -> None:
    print(f"{status} {label:<26} {detail}")


def check_python() -> None:
    v = sys.version_info
    s = OK if (3, 10) <= (v.major, v.minor) <= (3, 12) else WARN
    line(s, "Python", f"{v.major}.{v.minor}.{v.micro}  ({sys.executable})")
    if s == WARN:
        print("       Python 3.11 is the safest choice. 3.13 breaks some packages.")


def check_disk() -> None:
    root = os.environ.get("THESIS_ROOT", ".")
    try:
        free_gb = shutil.disk_usage(root).free / 1e9
    except Exception:
        free_gb = shutil.disk_usage(".").free / 1e9
    s = OK if free_gb > 120 else (WARN if free_gb > 60 else BAD)
    line(s, "Free disk", f"{free_gb:.0f} GB on the project drive")
    if s != OK:
        print("       COCO val + gym dataset + VLM weights need roughly 120 GB.")


def check_nvidia_smi() -> None:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=20,
        )
        if out.returncode != 0:
            line(BAD, "nvidia-smi", out.stderr.strip()[:80])
            return
        for row in out.stdout.strip().splitlines():
            line(OK, "GPU (driver level)", row.strip())
    except FileNotFoundError:
        line(BAD, "nvidia-smi", "not found. Install the NVIDIA driver.")
    except Exception as e:
        line(WARN, "nvidia-smi", str(e)[:80])


def check_torch() -> float:
    try:
        import torch
    except ImportError:
        line(BAD, "PyTorch", "not installed")
        return 0.0

    line(OK, "PyTorch", torch.__version__)
    if not torch.cuda.is_available():
        line(BAD, "CUDA available", "False -- you installed the CPU-only build")
        print("       Uninstall torch and reinstall from the CUDA index. See the guide.")
        return 0.0

    line(OK, "CUDA runtime", torch.version.cuda)
    name = torch.cuda.get_device_name(0)
    vram = torch.cuda.get_device_properties(0).total_memory / 1e9
    cap = torch.cuda.get_device_capability(0)
    line(OK, "GPU (torch level)", f"{name}  {vram:.1f} GB  sm_{cap[0]}{cap[1]}")

    # Blackwell cards need a recent CUDA build or every kernel fails at runtime.
    if cap[0] >= 12:
        major, minor = (int(x) for x in torch.version.cuda.split(".")[:2])
        if (major, minor) < (12, 8):
            line(BAD, "CUDA / GPU match",
                 "Blackwell GPU needs a cu128 or newer PyTorch build")
        else:
            line(OK, "CUDA / GPU match", "ok")

    # Real allocation test. torch.cuda.is_available() can pass and still fail here.
    try:
        x = torch.randn(4096, 4096, device="cuda", dtype=torch.float16)
        (x @ x).sum().item()
        del x
        torch.cuda.empty_cache()
        line(OK, "GPU compute test", "fp16 matmul succeeded")
    except Exception as e:
        line(BAD, "GPU compute test", str(e)[:80])
        return 0.0

    return vram


def check_packages() -> None:
    wanted = [
        ("ultralytics", "pose models"),
        ("cv2", "video decoding"),
        ("pandas", "metrics tables"),
        ("scipy", "rep detection"),
        ("matplotlib", "histograms"),
        ("transformers", "VLM"),
        ("accelerate", "VLM device placement"),
        ("bitsandbytes", "4-bit quantisation"),
        ("pycocotools", "COCO pose evaluation"),
    ]
    for mod, why in wanted:
        try:
            m = __import__(mod)
            ver = getattr(m, "__version__", "")
            line(OK, mod, f"{ver}  ({why})")
        except ImportError:
            line(BAD, mod, f"missing  ({why})")


def report_capacity(vram: float) -> None:
    if vram <= 0:
        return
    print("\nWhat fits in this much VRAM")
    print("-" * 56)
    budget = vram * 0.85  # leave headroom for activations and the image encoder

    entries = [
        ("YOLO pose, any size n/s/m/l/x, inference", 2.0),
        ("YOLO pose, training at batch 16", 8.0),
        ("7B VLM, 4-bit", 6.0),
        ("7B VLM, 8-bit", 9.0),
        ("7B VLM, fp16", 16.0),
        ("32B VLM, 4-bit", 20.0),
        ("72B VLM, 4-bit", 42.0),
    ]
    for label, need in entries:
        mark = "yes" if need <= budget else "no"
        print(f"  {mark:<4} {label:<42} ~{need:.0f} GB")

    print()
    if vram < 14:
        print("  At this size your VLM ceiling is a 7B in 4-bit. That is close to")
        print("  what Colab already gave you. The gain from going local is runtime")
        print("  without session limits, local disk, and speed, not bigger models.")
    elif vram < 26:
        print("  A 32B VLM in 4-bit fits. That is a real step up from Colab and is")
        print("  worth benchmarking against the 7B you already measured.")
    else:
        print("  You have room for a 72B in 4-bit. Check throughput before")
        print("  committing, since large models are slow per call.")


def main() -> None:
    print("=" * 56)
    print(f"  {platform.system()} {platform.release()}")
    print("=" * 56)
    check_python()
    check_disk()
    print()
    check_nvidia_smi()
    vram = check_torch()
    print()
    check_packages()
    report_capacity(vram)
    print("\nFix every [FAIL] before running any benchmark.")


if __name__ == "__main__":
    main()