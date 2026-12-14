"""Test configuration.

Environment is set before the app is imported so the tests never write to the
real ``work/eval_metrics`` answer file. Replay mode keeps the suite GPU-free.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TEST_ANSWERS = HERE / "test_answers.csv"

os.environ.setdefault("AGON_MODE", "replay")
os.environ.setdefault("AGON_REPLAY_DELAY_S", "0.05")
os.environ["AGON_ANSWERS_CSV"] = str(TEST_ANSWERS)
os.environ["AGON_ADMIN_TOKEN"] = ""


@pytest.fixture(autouse=True)
def clean_answers():
    TEST_ANSWERS.unlink(missing_ok=True)
    yield
    TEST_ANSWERS.unlink(missing_ok=True)
