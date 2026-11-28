#!/usr/bin/env python3
"""Build the barbell-biceps-curl study folder.

COPY ONLY. This script never moves, renames, or deletes an original file.

Modes
-----
--generate-lists   Create data/study/good_list.csv and bad_list.csv from the
                   Kaggle verified_data folder and validation_manifest.csv.
(default)          Dry run: validate the lists and print every planned copy.
--execute          Actually copy files (skips anything already at the target;
                   never overwrites). Appends to data/study/copy_log.txt.

Examples
--------
python code/build_study_folder.py --generate-lists
python code/build_study_folder.py
python code/build_study_folder.py --execute
"""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}
ALLOWED_FAULTS = ("short_rom", "trunk_lean", "shoulder_swing")

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET = Path(r"E:\archive\verified_data\verified_data")


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def rel_posix(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def is_video(name: str) -> bool:
    return Path(name).suffix.lower() in VIDEO_EXTS


def read_csv(path: Path, required: tuple[str, ...]) -> list[dict]:
    if not path.is_file():
        raise SystemExit(f"ERROR: CSV not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames:
            reader.fieldnames = [h.strip() for h in reader.fieldnames]
        missing = [c for c in required if c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(
                f"ERROR: {path} is missing column(s): {', '.join(missing)}\n"
                f"       Found: {reader.fieldnames}"
            )
        rows = []
        for line_no, raw in enumerate(reader, start=2):
            row = {}
            for key, value in raw.items():
                if key is None:
                    continue
                row[key.strip()] = (value or "").strip()
            row["_line"] = line_no
            rows.append(row)
    return rows


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def human_size(num: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024 or unit == "GB":
            return f"{num:.0f} {unit}" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024.0
    return f"{num:.1f} GB"


# --------------------------------------------------------------------------- #
# Dataset access (extracted folder OR zip archive)
# --------------------------------------------------------------------------- #
class Dataset:
    """Read-only view over a folder or a zip archive of videos."""

    def __init__(self, path: Path):
        self.path = path
        self.is_zip = path.is_file() and zipfile.is_zipfile(path)
        self._tmp: Path | None = None
        self._by_name: dict[str, list] = defaultdict(list)

        if self.is_zip:
            self._zip = zipfile.ZipFile(path)
            for info in self._zip.infolist():
                if info.is_dir() or not is_video(info.filename):
                    continue
                name = Path(info.filename.replace("\\", "/")).name
                self._by_name[name.lower()].append(info)
        elif path.is_dir():
            self._zip = None
            for item in path.rglob("*"):
                if item.is_file() and is_video(item.name):
                    self._by_name[item.name.lower()].append(item)
        else:
            raise SystemExit(f"ERROR: dataset path not found: {path}")

    # -- lookup -------------------------------------------------------------
    def relpath(self, ref) -> str:
        if self.is_zip:
            return ref.filename.replace("\\", "/")
        return rel_posix(ref, self.path)

    def display(self, ref) -> str:
        if self.is_zip:
            return f"{self.path}::{self.relpath(ref)}"
        return str(ref)

    def size(self, ref) -> int:
        return ref.file_size if self.is_zip else ref.stat().st_size

    def find(self, filename: str, source_folder: str = "") -> list:
        """All matches by basename (case-insensitive), source_folder first."""
        matches = list(self._by_name.get(Path(filename).name.lower(), []))

        def sort_key(ref):
            rel = self.relpath(ref).lower()
            top = rel.split("/")[0]
            preferred = 0 if source_folder and top == source_folder.lower() else 1
            return (preferred, rel)

        return sorted(matches, key=sort_key)

    def all_videos(self) -> list:
        refs = []
        for group in self._by_name.values():
            refs.extend(group)
        return refs

    # -- extraction ---------------------------------------------------------
    def materialize(self, ref) -> Path:
        """Return a real filesystem path for a member, extracting if needed."""
        if not self.is_zip:
            return ref
        if self._tmp is None:
            self._tmp = Path(tempfile.mkdtemp(prefix="study_good_"))
        target = self._tmp / self.relpath(ref)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            with self._zip.open(ref) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
        return target

    def cleanup(self) -> None:
        if self._tmp is not None:
            shutil.rmtree(self._tmp, ignore_errors=True)
            self._tmp = None


# --------------------------------------------------------------------------- #
# List generation
# --------------------------------------------------------------------------- #
def infer_source_folder(dataset: Dataset, ref) -> str:
    rel = dataset.relpath(ref)
    top = rel.split("/")[0].lower()
    if top in ("verified_data", "raw_data"):
        return top
    root_name = dataset.path.name.lower()
    if "verified" in root_name:
        return "verified_data"
    if "raw" in root_name:
        return "raw_data"
    return "verified_data"


def generate_lists(root: Path, dataset_path: Path, manifest: Path,
                   good_count: int, force: bool) -> None:
    study = root / "data" / "study"
    good_csv = study / "good_list.csv"
    bad_csv = study / "bad_list.csv"

    if not force:
        existing = [str(p) for p in (good_csv, bad_csv) if p.exists()]
        if existing:
            raise SystemExit(
                "ERROR: refusing to overwrite existing list(s):\n  "
                + "\n  ".join(existing)
                + "\nRe-run with --force if you really want to regenerate them."
            )

    ds = Dataset(dataset_path)
    try:
        videos = [v for v in ds.all_videos()
                  if "barbell biceps curl" in ds.relpath(v).lower()]
        videos.sort(key=lambda v: ds.relpath(v).lower())

        btc = [v for v in videos if "data_btc" in ds.relpath(v).lower()]
        crawl = [v for v in videos if "data_crawl" in ds.relpath(v).lower()]
        rest = [v for v in videos if v not in btc and v not in crawl]

        # Deterministic mix: prefer data_btc, then data_crawl, then anything.
        target_btc = min(len(btc), max(0, good_count - min(4, len(crawl))))
        picked = btc[:target_btc] + crawl[:good_count - target_btc]
        if len(picked) < good_count:
            used = {ds.relpath(v) for v in picked}
            picked += [v for v in rest if ds.relpath(v) not in used][:good_count - len(picked)]
        if len(picked) < good_count:
            raise SystemExit(
                f"ERROR: only found {len(picked)} barbell-biceps-curl videos in "
                f"{dataset_path}, need {good_count}."
            )

        good_rows = []
        for ref in picked:
            partition = ds.relpath(ref).split("/")[0]
            good_rows.append({
                "filename": Path(ds.relpath(ref)).name,
                "source_folder": infer_source_folder(ds, ref),
                "reason": f"verified good-form sample ({partition})",
            })
    finally:
        ds.cleanup()

    # ---- bad list from the validation manifest ---------------------------
    manifest_rows = read_csv(manifest, ("filename", "exercise", "fault_type",
                                        "fault_type_code"))
    recorded = root / "data" / "recorded"
    recorded_names: dict[str, list[Path]] = defaultdict(list)
    for item in recorded.rglob("*"):
        if item.is_file() and is_video(item.name):
            recorded_names[item.name.lower()].append(item)

    fault_map = {
        "partial_rom": "short_rom",
        "short_rom": "short_rom",
        "trunk_lean": "trunk_lean",
        "shoulder_swing": "shoulder_swing",
        # Body wobble is torso instability in this manifest; map it to
        # trunk_lean and keep the original label in the reason column.
        "body_wobble": "trunk_lean",
    }

    bad_rows = []
    skipped = []
    seen = set()
    for row in manifest_rows:
        exercise = row["exercise"].lower().replace("-", " ").strip()
        if exercise != "barbell biceps curl":
            continue
        filename = row["filename"]
        key = filename.lower()
        if key in seen:
            skipped.append((filename, "duplicate row in manifest"))
            continue
        code = row["fault_type_code"].lower().strip()
        fault = fault_map.get(code)
        if fault is None:
            skipped.append((filename, f"fault code '{code}' has no allowed mapping"))
            continue
        if key not in recorded_names:
            skipped.append((filename, "file not found under data/recorded"))
            continue
        seen.add(key)
        reason = row["fault_type"].strip()
        if row.get("notes"):
            reason += f"; {row['notes'].strip()}"
        if code != fault:
            reason = f"mapped from manifest code '{code}': {reason}"
        bad_rows.append({"filename": filename, "fault": fault, "reason": reason})

    order = {f: i for i, f in enumerate(ALLOWED_FAULTS)}
    bad_rows.sort(key=lambda r: (order[r["fault"]], r["filename"].lower()))

    write_csv(good_csv, ["filename", "source_folder", "reason"], good_rows)
    write_csv(bad_csv, ["filename", "fault", "reason"], bad_rows)

    print(f"Wrote {good_csv}  ({len(good_rows)} good rows)")
    for r in good_rows:
        print(f"  good  {r['filename']}  [{r['source_folder']}]  {r['reason']}")
    print(f"Wrote {bad_csv}  ({len(bad_rows)} bad rows)")
    for r in bad_rows:
        print(f"  bad   {r['filename']}  [{r['fault']}]  {r['reason']}")
    if skipped:
        print("Skipped manifest rows:")
        for name, why in skipped:
            print(f"  - {name}: {why}")
    if not (10 <= len(good_rows) <= 18):
        print(f"WARN: good count {len(good_rows)} is outside the 10-18 target.")
    if not (5 <= len(bad_rows) <= 9):
        print(f"WARN: bad count {len(bad_rows)} is outside the 5-9 target.")


# --------------------------------------------------------------------------- #
# Build (validate -> plan -> copy)
# --------------------------------------------------------------------------- #
def build(root: Path, dataset_path: Path, good_csv: Path, bad_csv: Path,
          execute: bool) -> int:
    study = root / "data" / "study"
    good_dir = study / "good"
    bad_root = study / "bad"
    fault_dirs = {f: bad_root / f for f in ALLOWED_FAULTS}
    log_path = study / "copy_log.txt"

    # 1. Create missing folders; leave existing ones untouched.
    for folder in [good_dir, *fault_dirs.values()]:
        folder.mkdir(parents=True, exist_ok=True)
    print("Target folders ready:")
    for folder in [good_dir, *fault_dirs.values()]:
        print(f"  {folder}")

    good_rows = read_csv(good_csv, ("filename", "source_folder", "reason"))
    bad_rows = read_csv(bad_csv, ("filename", "fault", "reason"))

    ds = Dataset(dataset_path)
    recorded = root / "data" / "recorded"
    recorded_names: dict[str, list[Path]] = defaultdict(list)
    for item in recorded.rglob("*"):
        if item.is_file() and is_video(item.name):
            recorded_names[item.name.lower()].append(item)

    errors: list[str] = []
    notes: list[str] = []

    # ---- validation: good ------------------------------------------------
    good_name_counts = Counter(r["filename"].lower() for r in good_rows if r["filename"])
    for name, count in good_name_counts.items():
        if count > 1:
            errors.append(f"good_list: '{name}' appears {count} times")
    for row in good_rows:
        if not row["filename"]:
            errors.append(f"good_list line {row['_line']}: empty filename")
        if row["source_folder"].lower() not in ("verified_data", "raw_data"):
            notes.append(
                f"good_list line {row['_line']}: source_folder "
                f"'{row['source_folder']}' is not verified_data/raw_data"
            )

    # ---- validation: bad -------------------------------------------------
    bad_name_counts = Counter(r["filename"].lower() for r in bad_rows if r["filename"])
    for name, count in bad_name_counts.items():
        if count > 1:
            errors.append(f"bad_list: '{name}' appears {count} times")
    for row in bad_rows:
        if not row["filename"]:
            errors.append(f"bad_list line {row['_line']}: empty filename")
        if row["fault"] not in ALLOWED_FAULTS:
            errors.append(
                f"bad_list line {row['_line']}: invalid fault '{row['fault']}' "
                f"(allowed: {', '.join(ALLOWED_FAULTS)})"
            )

    overlap = sorted(set(good_name_counts) & set(bad_name_counts))
    for name in overlap:
        errors.append(f"filename appears in BOTH good and bad: '{name}'")

    # ---- resolve good sources -------------------------------------------
    good_plan = []
    for idx, row in enumerate(good_rows, start=1):
        name = row["filename"]
        matches = ds.find(name, row["source_folder"])
        if len(matches) == 0:
            errors.append(f"good_list line {row['_line']}: not found in dataset: {name}")
            continue
        if len(matches) > 1:
            where = "; ".join(ds.relpath(m) for m in matches)
            errors.append(
                f"good_list line {row['_line']}: '{name}' found {len(matches)} "
                f"times in dataset ({where})"
            )
            continue
        ref = matches[0]
        good_plan.append({
            "idx": idx,
            "filename": name,
            "ref": ref,
            "src_display": ds.display(ref),
            "size": ds.size(ref),
            "dest": good_dir / f"good_{idx:02d}_{name}",
        })

    # ---- resolve bad sources --------------------------------------------
    bad_plan = []
    for idx, row in enumerate(bad_rows, start=1):
        name = row["filename"]
        fault = row["fault"]
        matches = recorded_names.get(Path(name).name.lower(), [])
        if len(matches) == 0:
            errors.append(f"bad_list line {row['_line']}: not found under data/recorded: {name}")
            continue
        if len(matches) > 1:
            where = "; ".join(str(m) for m in matches)
            errors.append(
                f"bad_list line {row['_line']}: '{name}' found {len(matches)} "
                f"times under data/recorded ({where})"
            )
            continue
        if fault not in ALLOWED_FAULTS:
            continue  # already reported above
        src = matches[0]
        bad_plan.append({
            "idx": idx,
            "filename": name,
            "fault": fault,
            "ref": src,
            "src_display": str(src),
            "size": src.stat().st_size,
            "dest": fault_dirs[fault] / f"bad_{idx:02d}_{name}",
        })

    # ---- report ----------------------------------------------------------
    good_counts = Counter(p["fault"] for p in bad_plan) if bad_plan else Counter()
    bad_per_fault = {f: sum(1 for p in bad_plan if p["fault"] == f) for f in ALLOWED_FAULTS}

    print("\n=== VALIDATION ===")
    print(f"Good rows : {len(good_rows)}  (resolved {len(good_plan)})")
    print(f"Bad rows  : {len(bad_rows)}  (resolved {len(bad_plan)})")
    print(f"Overlap   : {'none' if not overlap else ', '.join(overlap)}")
    print(f"Counts    : good={len(good_plan)}, "
          f"bad total={len(bad_plan)} "
          f"({', '.join(f'{f}={bad_per_fault[f]}' for f in ALLOWED_FAULTS)})")
    if not (10 <= len(good_plan) <= 18):
        print(f"WARN: good count {len(good_plan)} is outside the 10-18 target.")
    if not (5 <= len(bad_plan) <= 9):
        print(f"WARN: bad count {len(bad_plan)} is outside the 5-9 target.")
    for note in notes:
        print(f"NOTE: {note}")
    for err in errors:
        print(f"ERROR: {err}")

    # ---- plan ------------------------------------------------------------
    print("\n=== PLANNED COPIES ===")
    planned = 0
    skipped = 0
    for item in good_plan + bad_plan:
        dest = item["dest"]
        if dest.exists():
            skipped += 1
            print(f"[SKIP] {item['src_display']} -> {dest}  (destination already exists)")
        else:
            planned += 1
            print(f"[COPY] {item['src_display']} -> {dest}  ({human_size(item['size'])})")
    print(f"\nPlanned: {planned} copy/copies, {skipped} already present.")

    if errors:
        print("\nValidation errors found. No files will be copied until these are fixed.")
        ds.cleanup()
        return 2

    if not execute:
        print("\nDRY RUN ONLY - nothing was copied.")
        print("Review the plan above, then re-run with --execute to perform the copies.")
        ds.cleanup()
        return 0

    # ---- execute ---------------------------------------------------------
    print("\n=== COPYING ===")
    copied = 0
    already = 0
    log_lines = []
    for item in good_plan + bad_plan:
        dest = item["dest"]
        if dest.exists():
            already += 1
            log_lines.append(f"# SKIP (exists) {item['src_display']} -> {dest}")
            print(f"[SKIP] {dest}")
            continue
        src_path = ds.materialize(item["ref"])
        shutil.copy2(src_path, dest)
        copied += 1
        log_lines.append(f"{item['src_display']} -> {dest}")
        print(f"[COPY] {dest}")

    ds.cleanup()

    with log_path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# run {datetime.now().isoformat(timespec='seconds')}\n")
        for line in log_lines:
            fh.write(line + "\n")

    print(f"\nDone. Copied {copied}, skipped {already} existing. Log: {log_path}")
    return 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the barbell-biceps-curl study folder (copy-only)."
    )
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT,
                        help=f"project root (default: {DEFAULT_ROOT})")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET,
                        help=f"Kaggle dataset folder or zip (default: {DEFAULT_DATASET})")
    parser.add_argument("--good-csv", type=Path, default=None,
                        help="default: <root>/data/study/good_list.csv")
    parser.add_argument("--bad-csv", type=Path, default=None,
                        help="default: <root>/data/study/bad_list.csv")
    parser.add_argument("--manifest", type=Path, default=None,
                        help="default: <root>/data/recorded/validation_manifest.csv")
    parser.add_argument("--generate-lists", action="store_true",
                        help="write good_list.csv and bad_list.csv, then exit")
    parser.add_argument("--good-count", type=int, default=12,
                        help="number of good videos to select when generating (default: 12)")
    parser.add_argument("--force", action="store_true",
                        help="with --generate-lists, overwrite existing CSVs")
    parser.add_argument("--execute", action="store_true",
                        help="actually copy; without this the script is a dry run")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    dataset = args.dataset.resolve()
    good_csv = (args.good_csv or root / "data" / "study" / "good_list.csv").resolve()
    bad_csv = (args.bad_csv or root / "data" / "study" / "bad_list.csv").resolve()
    manifest = (args.manifest or root / "data" / "recorded" / "validation_manifest.csv").resolve()

    print(f"Project root : {root}")
    print(f"Dataset      : {dataset}")
    print(f"Good CSV     : {good_csv}")
    print(f"Bad CSV      : {bad_csv}")
    print(f"Mode         : {'EXECUTE' if args.execute else 'DRY RUN'}")

    if args.generate_lists:
        generate_lists(root, dataset, manifest, args.good_count, args.force)
        return 0

    return build(root, dataset, good_csv, bad_csv, args.execute)


if __name__ == "__main__":
    sys.exit(main())
