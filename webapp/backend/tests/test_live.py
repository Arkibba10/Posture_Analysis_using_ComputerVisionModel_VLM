"""Tests for the live pose WebSocket.

These never load YOLO or the form model. A fake session stands in for the pose
service so the wire protocol is tested on any machine, including one that only
has the base requirements installed.
"""

from __future__ import annotations

import collections

from fastapi.testclient import TestClient

from app import live
from app.main import app


def client() -> TestClient:
    return TestClient(app)


# --------------------------------------------------------------- keypoints


def test_keypoints_are_normalised_clamped_and_rounded():
    row: list[float] = [1.0]
    coords = [[0.0, 0.0, 0.1], [320.0, 240.0, 0.987], [9999.0, -100.0, 0.5]]
    while len(coords) < 17:
        coords.append([160.0, 120.0, 0.4])
    for x, y, confidence in coords:
        row.extend([x, y, confidence])

    points = live._keypoints_payload(row, (240, 320, 3))

    assert len(points) == 17
    assert points[0] == [0.0, 0.0, 0.1]
    assert points[1] == [1.0, 1.0, 0.987]
    # A joint just off the frame is clamped slightly outside the picture.
    assert points[2] == [1.25, -0.25, 0.5]
    assert points[3] == [0.5, 0.5, 0.4]


def test_keypoints_missing_short_or_zero_sized_frame_stays_empty():
    assert live._keypoints_payload(None, (240, 320, 3)) == []
    assert live._keypoints_payload([1.0, 2.0], (240, 320, 3)) == []
    assert live._keypoints_payload([0.0] * (1 + 17 * 3), (0, 320, 3)) == []


# --------------------------------------------------------------- stance cues


def stance_points() -> list[list[float]]:
    points = [[0.5, 0.5, 0.9] for _ in range(17)]
    points[5] = [0.40, 0.30, 0.9]   # left shoulder
    points[6] = [0.60, 0.30, 0.9]   # right shoulder
    points[7] = [0.38, 0.45, 0.9]   # left elbow
    points[8] = [0.62, 0.45, 0.9]   # right elbow
    points[11] = [0.42, 0.60, 0.9]  # left hip
    points[12] = [0.58, 0.60, 0.9]  # right hip
    return points


def test_stance_report_returns_ok_and_a_setup_cue_for_a_framed_athlete():
    report = live._stance_report(stance_points(), "barbell_biceps_curl")
    assert report["state"] == "ok"
    assert report["label"] == "Stance looks good"
    tones = {cue["tone"] for cue in report["cues"]}
    assert "good" in tones
    assert any(cue["id"] == "setup" for cue in report["cues"])


def test_stance_report_asks_to_recentre_when_off_to_one_side():
    points = stance_points()
    for index in (5, 6, 7, 8, 11, 12):
        points[index][0] += 0.25
    report = live._stance_report(points, "squat")
    assert report["state"] == "adjust"
    assert any(cue["id"] == "centre" for cue in report["cues"])


def test_stance_report_asks_to_step_closer_when_shoulders_are_small():
    points = stance_points()
    points[5][0], points[6][0] = 0.48, 0.52
    report = live._stance_report(points, "squat")
    assert any(cue["id"] == "distance_far" for cue in report["cues"])


def test_stance_report_names_the_lower_shoulder():
    points = stance_points()
    points[6][1] = 0.40  # right shoulder lower in the frame
    report = live._stance_report(points, "squat")
    shoulder = next(cue for cue in report["cues"] if cue["id"] == "shoulder_tilt")
    assert "right shoulder" in shoulder["text"]


def test_stance_report_is_unknown_without_a_person():
    assert live._stance_report([], "squat")["state"] == "unknown"
    assert live._stance_report(stance_points()[:4], "squat")["state"] == "unknown"


def test_cue_hysteresis_holds_a_cue_then_expires():
    session = object.__new__(live.LiveSession)
    session._cue_seen = {}
    session._cue_hold_s = 1.2
    cue = {"id": "centre", "text": "Move toward the middle.", "tone": "fix"}

    kept = session._stabilise_cues([cue], 10.0)
    assert [item["id"] for item in kept] == ["centre"]
    # Still held just inside the window, even though the cue is not re-sent.
    kept = session._stabilise_cues([], 11.0)
    assert [item["id"] for item in kept] == ["centre"]
    # Dropped once the hold window has passed.
    assert session._stabilise_cues([], 12.5) == []


class _Frame:
    shape = (1, 1, 3)


class _Tracker:
    last_angle = 90.0

    def push(self, *args: object, **kwargs: object) -> None:
        return None

    def poll(self, force: bool = False) -> list:
        return []


def test_process_payload_carries_cues_and_stance(monkeypatch):
    points = stance_points()
    row: list[float] = [1.0]
    for x, y, confidence in points:
        row.extend([x, y, confidence])
    monkeypatch.setattr(live.POSE, "infer", lambda frame: row)

    session = object.__new__(live.LiveSession)
    session.exercise = "barbell_biceps_curl"
    session.tracker = _Tracker()
    session.started = 0.0
    session.index = 0
    session.frames = 0
    session.stats = collections.Counter()
    session.last_rep = None
    session.last_angle = None
    session.last_pose_ms = 0.0
    session._times = collections.deque(maxlen=40)
    session._cue_seen = {}
    session._cue_hold_s = 1.2

    payload = session.process(_Frame())

    assert payload["type"] == "frame"
    assert len(payload["keypoints"]) == 17
    assert payload["stance"]["state"] == "ok"
    assert payload["cues"]
    assert all({"id", "text", "tone"} <= set(cue) for cue in payload["cues"])



# --------------------------------------------------------------- protocol


class FakeSession:
    """Minimal stand-in for live.LiveSession."""

    def __init__(self) -> None:
        self.index = 0
        self.processed = 0
        self.stats = {"reps": 0, "flagged": 0, "unscored": 0}

    def ready_payload(self) -> dict:
        return {
            "type": "ready",
            "exercise": "lat_pulldown",
            "title": "Lat pulldown",
            "device": "cpu",
            "poseModel": "yolo11n-pose.pt",
            "formScoring": False,
            "formNote": "disabled for test",
            "privacy": "test frames are not stored",
            "maxFps": 10.0,
        }

    def process(self, frame: object) -> dict:
        self.index += 1
        self.processed += 1
        self.stats["reps"] += 1
        return {
            "type": "frame",
            "n": self.index,
            "t": 0.1,
            "keypoints": [[0.5, 0.5, 0.9] for _ in range(17)],
            "detected": True,
            "reps": self.stats["reps"],
            "flagged": 0,
            "unscored": 0,
            "angle": 90.0,
            "poseMs": 1.0,
            "fps": 10.0,
            "newReps": [],
            "lastRep": None,
        }

    def summary(self) -> dict:
        return {
            "type": "end",
            "exercise": "lat_pulldown",
            "frames": self.index,
            "seconds": 0.2,
            "reps": self.stats["reps"],
            "flagged": 0,
            "unscored": 0,
            "formScoring": False,
        }


def test_live_websocket_streams_frames_and_summary(monkeypatch):
    session = FakeSession()
    monkeypatch.setattr(live, "create_session", lambda exercise: session)
    monkeypatch.setattr(live, "decode_jpeg", lambda data: b"frame")

    with client() as http:
        with http.websocket_connect("/api/live/stream") as ws:
            ws.send_json({"type": "start", "exercise": "lat_pulldown"})
            ready = ws.receive_json()
            assert ready["type"] == "ready"
            assert ready["exercise"] == "lat_pulldown"
            assert ready["maxFps"] == 10.0

            for expected in (1, 2):
                ws.send_bytes(b"\xff\xd8fake-jpeg")
                frame = ws.receive_json()
                assert frame["type"] == "frame"
                assert frame["n"] == expected
                assert len(frame["keypoints"]) == 17
                assert frame["reps"] == expected

            ws.send_json({"type": "stop"})
            end = ws.receive_json()
            assert end["type"] == "end"
            assert end["frames"] == 2
            assert end["reps"] == 2

    assert session.processed == 2


def test_live_websocket_requires_a_start_message(monkeypatch):
    def fail(exercise: str) -> None:  # pragma: no cover - must not run
        raise AssertionError("a session should not be built without a start message")

    monkeypatch.setattr(live, "create_session", fail)

    with client() as http:
        with http.websocket_connect("/api/live/stream") as ws:
            ws.send_json({"type": "hello"})
            error = ws.receive_json()
            assert error["type"] == "error"
            assert error["code"] == "bad_start"


def test_live_websocket_rejects_an_unsupported_exercise(monkeypatch):
    def fail(exercise: str) -> None:  # pragma: no cover - must not run
        raise AssertionError("an unsupported movement should be rejected before a session")

    monkeypatch.setattr(live, "create_session", fail)

    with client() as http:
        with http.websocket_connect("/api/live/stream") as ws:
            ws.send_json({"type": "start", "exercise": "juggling"})
            error = ws.receive_json()
            assert error["type"] == "error"
            assert error["code"] == "unsupported_exercise"


def test_live_websocket_reports_pose_unavailable(monkeypatch):
    def unavailable(exercise: str) -> None:
        raise live.LiveUnavailable(
            "pose_unavailable",
            "Install ultralytics and the pose weights on the GPU host.",
        )

    monkeypatch.setattr(live, "create_session", unavailable)

    with client() as http:
        with http.websocket_connect("/api/live/stream") as ws:
            ws.send_json({"type": "start", "exercise": "lat_pulldown"})
            error = ws.receive_json()
            assert error["type"] == "error"
            assert error["code"] == "pose_unavailable"
            assert "ultralytics" in error["message"]
