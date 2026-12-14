from __future__ import annotations

import io
import time

from fastapi.testclient import TestClient

from app.main import app


def client() -> TestClient:
    return TestClient(app)


def wait_for_job(http: TestClient, job_id: str, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        response = http.get(f"/api/sessions/{job_id}")
        assert response.status_code == 200
        payload = response.json()
        if payload["status"] in {"succeeded", "failed"}:
            return payload
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def upload(http: TestClient, *, filename: str = "clip.mp4", consent: bool = True):
    return http.post(
        "/api/sessions",
        files={"file": (filename, io.BytesIO(b"fake video bytes"), "video/mp4")},
        data={"exercise": "barbell_curl", "faceMask": "true", "consent": str(consent).lower()},
    )


def test_health_reports_mode():
    response = client().get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["mode"] == "replay"
    assert body["ratingPackageFound"] is True


def test_consent_is_required():
    response = upload(client(), consent=False)
    assert response.status_code == 400
    assert "Consent" in response.json()["detail"]


def test_upload_runs_and_returns_a_recorded_session():
    with client() as http:
        response = upload(http)
        assert response.status_code == 202
        job = response.json()
        assert job["mode"] == "replay"

        done = wait_for_job(http, job["id"])
        assert done["status"] == "succeeded", done.get("error")
        session = done["session"]
        assert session["mode"] == "replay"
        assert session["replayNote"]
        assert "not an analysis of the clip you uploaded" in session["replayNote"]
        assert session["counts"]["total"] == len(session["reps"])
        assert session["privacy"] in {"masked", "raw", "overlay", "skeleton"}
        for rep in session["reps"]:
            assert rep["status"] in {"matched", "flagged", "not_scored"}
            if rep["status"] == "not_scored":
                assert rep["feedback"] is None or rep["feedback"]["source"] == "quality_gate"


def test_upload_rejects_unknown_extension():
    response = upload(client(), filename="clip.exe")
    assert response.status_code == 415


def test_upload_rejects_unknown_exercise():
    with client() as http:
        response = http.post(
            "/api/sessions",
            files={"file": ("clip.mp4", io.BytesIO(b"x"), "video/mp4")},
            data={"exercise": "not_a_lift", "faceMask": "true", "consent": "true"},
        )
        assert response.status_code == 422


def test_review_package_excludes_the_unverified_item():
    with client() as http:
        overview = http.get("/api/review/overview").json()
        assert overview["total"] == 21
        assert overview["available"] == 20
        assert [item["id"] for item in overview["excluded"]] == ["R12"]
        assert "incorrect folder" in overview["excluded"][0]["reasons"][0]


def test_review_items_do_not_leak_group_or_key_fields():
    with client() as http:
        items = http.get("/api/review/items").json()
    assert len(items) == 20
    assert {item["id"] for item in items} == {f"R{i:02d}" for i in range(1, 22)} - {"R12"}
    allowed = {"id", "exercise", "title", "feedbackText", "clipUrl", "pictureUrl", "durationMs"}
    for item in items:
        assert set(item) == allowed
    text = str(items).lower()
    for word in ("good_heldout", "bad_fault", "tp", "fn", "tn", "fp", "rating_key", "group"):
        assert word not in text


def test_clip_and_picture_are_served_and_unknown_ids_are_404():
    with client() as http:
        clip = http.get("/api/review/items/R01/clip")
        assert clip.status_code == 200
        assert clip.headers["content-type"].startswith("video/mp4")
        picture = http.get("/api/review/items/R01/picture")
        assert picture.status_code == 200
        assert picture.headers["content-type"].startswith("image/jpeg")
        assert http.get("/api/review/items/R99/clip").status_code == 404
        assert http.get("/api/review/items/R12/clip").status_code == 404


def test_reviewer_answer_is_saved_and_exported():
    with client() as http:
        response = http.post(
            "/api/review/answers",
            json={
                "itemId": "R01",
                "rater": "Rater C",
                "verdict": "incorrect",
                "comment": "=HYPERLINK(\"http://example\")",
            },
        )
        assert response.status_code == 200
        overview = http.get("/api/review/overview").json()
        assert overview["completed"] == 1
        assert overview["raters"] == ["Rater C"]

        export = http.get("/api/review/export.csv")
        assert export.status_code == 200
        body = export.text
        assert "item_id,rater,verdict,comment,savedAt" in body
        assert "R01,Rater C,incorrect" in body
        assert "'=HYPERLINK" in body


def test_excluded_item_cannot_be_answered():
    with client() as http:
        response = http.post(
            "/api/review/answers",
            json={
                "itemId": "R12",
                "rater": "Rater C",
                "verdict": "correct",
                "comment": "",
            },
        )
        assert response.status_code == 409


def test_admin_summary_reports_counts_not_percentages():
    with client() as http:
        response = http.get("/api/admin/summary")
        assert response.status_code == 200
        body = response.json()
        headline = {row["exercise"]: row for row in body["validated"]}
        assert headline["lat_pulldown"]["detected"] == 10
        assert headline["lat_pulldown"]["faults"] == 11
        assert headline["barbell_biceps_curl"]["detected"] == 8
        assert headline["barbell_biceps_curl"]["faults"] == 11
        assert body["integrity"]["failed"] == ["R12"]
        counts_only = {row["exercise"]: row for row in body["countsOnly"]}
        assert counts_only["deadlift"]["tn"] == 10
        assert counts_only["pull_up"]["tn"] == 37
        serialized = str(body)
        assert "%" not in serialized


def test_replay_does_not_substitute_a_different_exercise(monkeypatch, tmp_path):
    from app import config, pipeline

    curl = tmp_path / "20261128_035231_barbell_biceps_curl"
    curl.mkdir()
    monkeypatch.setattr(pipeline, "_recorded_sessions", lambda: [curl])
    monkeypatch.setattr(config, "REPLAY_SESSION", "")

    assert pipeline._pick_replay_session("barbell_biceps_curl") == curl
    # No squat recording exists, so replay must refuse rather than borrow the curl.
    assert pipeline._pick_replay_session("squat") is None


def test_every_supported_movement_is_accepted_by_the_upload_route():
    from app import config

    assert config.WEB_TO_PIPELINE["squat"] == "squat"
    assert set(config.WEB_TO_PIPELINE) == {
        "barbell_curl",
        "bench_press",
        "deadlift",
        "hammer_curl",
        "lat_pulldown",
        "pull_up",
        "push_up",
        "shoulder_press",
        "squat",
    }


def test_uploaded_clip_is_served_but_only_from_the_upload_folder(monkeypatch, tmp_path):
    from app import config, main as main_module

    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    clip = upload_dir / "upload_deadbeef.mp4"
    clip.write_bytes(b"fake video bytes")
    monkeypatch.setattr(config, "UPLOAD_DIR", upload_dir)

    payload = {
        "id": "ses_test_clip",
        "mode": "real",
        "session": {"source": str(clip)},
    }
    monkeypatch.setattr(main_module, "load_job", lambda job_id: payload)

    with client() as http:
        response = http.get("/api/sessions/ses_test_clip/clip")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("video/mp4")
        assert response.content == b"fake video bytes"

    # A session pointing anywhere outside the upload folder must not be served.
    outside = tmp_path / "recorded.mp4"
    outside.write_bytes(b"not an upload")
    monkeypatch.setattr(
        main_module,
        "load_job",
        lambda job_id: {"id": job_id, "mode": "real", "session": {"source": str(outside)}},
    )
    with client() as http:
        assert http.get("/api/sessions/ses_test_clip/clip").status_code == 404


def test_processed_preview_is_served_only_from_session_outputs(monkeypatch, tmp_path):
    from app import config, main as main_module

    out_dir = tmp_path / "session_outputs"
    out_dir.mkdir()
    preview = out_dir / "preview.mp4"
    preview.write_bytes(b"processed bytes")
    monkeypatch.setattr(config, "JOBS_SESSION_DIR", out_dir)

    payload = {
        "id": "ses_test_processed",
        "mode": "real",
        "processedPath": str(preview),
    }
    monkeypatch.setattr(main_module, "load_job", lambda job_id: payload)

    with client() as http:
        response = http.get("/api/sessions/ses_test_processed/processed")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("video/mp4")
        assert response.content == b"processed bytes"

    # A job must not be able to point this endpoint outside session outputs.
    outside = tmp_path / "recorded.mp4"
    outside.write_bytes(b"not a preview")
    monkeypatch.setattr(
        main_module,
        "load_job",
        lambda job_id: {
            "id": job_id,
            "mode": "real",
            "processedPath": str(outside),
        },
    )
    with client() as http:
        assert http.get("/api/sessions/ses_test_processed/processed").status_code == 404
