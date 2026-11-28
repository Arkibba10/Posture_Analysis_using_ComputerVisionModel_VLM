from pathlib import Path

import train_form_oneclass as t

good_root = Path(r"E:\G12\G12")
bad_root = good_root / "bad_run"
manifest = good_root / "data" / "recorded" / "validation_manifest.csv"

good = t.load_reps(good_root, exclude_incorrect=True)
bad = t.attach_manifest(t.load_reps(bad_root), manifest,
                        t.build_source_index(bad_root))

for ex in ("barbell_biceps_curl", "bench_press", "deadlift", "hammer_curl",
           "lat_pulldown", "pull_up", "push_up", "shoulder_press", "squat"):
    gg = good[good["exercise"] == ex].copy()
    bb = bad[bad["exercise"] == ex].copy()
    gg, _ = t.apply_gates(gg, 0.55, 0.30, 1.40)
    bb, _ = t.apply_gates(bb, 0.55, 0.30, 1.40)
    fault = bb[bb["fault_group"] == "fault"]
    control = bb[bb["fault_group"] == "control"]
    print(f"{ex:22s} good_videos={gg.video_id.nunique():3d} "
          f"good_reps={len(gg):3d} fault_videos={fault.video_id.nunique():2d} "
          f"fault_reps={len(fault):2d} control_videos={control.video_id.nunique():2d} "
          f"control_reps={len(control):2d}")
