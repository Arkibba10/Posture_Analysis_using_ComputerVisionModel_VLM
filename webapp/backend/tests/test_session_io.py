import json

from app.session_io import parse_session_dir


def _points() -> list[list[float]]:
    return [[round(-1.0 + 0.1 * i, 3), round(-1.0 + 0.12 * i, 3), 0.9] for i in range(17)]


def _session(tmp_path, *, flagged: bool, reasons: str):
    folder = tmp_path / "20260101_000000_squat"
    folder.mkdir()
    (folder / "summary.json").write_text(
        json.dumps({"exercise": "squat", "privacy": "masked", "frames": 60}),
        encoding="utf-8",
    )
    (folder / "reps.csv").write_text(
        "rep_no,t_end_s,duration_s,side,gate,flagged,reasons,rom_deg\n"
        f"1,2.0,1.5,left,,{flagged},{reasons},90.0\n",
        encoding="utf-8",
    )
    (folder / "poses.json").write_text(
        json.dumps(
            {
                "exercise": "squat",
                "reps": {"1": {"side": "left", "points": _points()}},
            }
        ),
        encoding="utf-8",
    )
    parsed = parse_session_dir(folder, mode="real")
    assert parsed is not None
    assert len(parsed.reps) == 1
    return parsed.reps[0]


def test_pose_pair_is_attached_to_a_rep(tmp_path):
    rep = _session(tmp_path, flagged=False, reasons="")

    assert rep.status == "matched"
    assert rep.side == "left"
    assert rep.keypoints is not None and len(rep.keypoints) == 17
    # Reference points may contain nulls for joints the detector missed.
    assert rep.reference is not None and len(rep.reference) == 17
    assert any(point is not None for point in rep.reference)
    assert rep.referenceReps and rep.referenceReps > 0


def test_flag_names_are_read_from_the_reason_text(tmp_path):
    rep = _session(tmp_path, flagged=True, reasons="rom_deg low (60%)")

    assert rep.status == "flagged"
    assert rep.flaggedFeatures == ["rom_deg"]
