"""Tiny JSON persistence for jobs and review answers.

No database is used on purpose: the thesis runs on one machine and every job is
already represented by a folder of pipeline outputs. Jobs are one JSON file per
session; writes are atomic so a poll never reads a half-written file.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any, Iterable

from . import config

_LOCK = threading.RLock()


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def write_json(path: Path, payload: dict[str, Any]) -> None:
    with _LOCK:
        _atomic_write(path, json.dumps(payload, indent=2, ensure_ascii=False, default=str))


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        with _LOCK:
            return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def job_path(job_id: str) -> Path:
    return config.JOBS_DIR / f"{job_id}.json"


def save_job(payload: dict[str, Any]) -> None:
    write_json(job_path(str(payload["id"])), payload)


def load_job(job_id: str) -> dict[str, Any] | None:
    return read_json(job_path(job_id))


def list_jobs() -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    if not config.JOBS_DIR.is_dir():
        return jobs
    for path in config.JOBS_DIR.glob("*.json"):
        payload = read_json(path)
        if payload and payload.get("id"):
            jobs.append(payload)
    jobs.sort(key=lambda item: str(item.get("createdAt", "")), reverse=True)
    return jobs


def append_log(job_id: str, line: str, limit: int = 40) -> None:
    with _LOCK:
        payload = load_job(job_id)
        if payload is None:
            return
        log = list(payload.get("log") or [])
        log.append(line.rstrip())
        payload["log"] = log[-limit:]
        save_job(payload)


def export_rows(path: Path, fieldnames: Iterable[str]) -> list[dict[str, str]]:
    import csv

    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))
