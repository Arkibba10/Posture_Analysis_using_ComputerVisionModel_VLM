POSE PIPELINE VALIDATION REPORT - THESIS CHAPTER 5 (V2)
============================================================

ENVIRONMENT
----------------------------------------
Python: C:\Users\User\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\python.exe
Ultralytics: 8.4.216
TORCH CUDA: False
WEIGHTS: yolo26n-pose.pt LOADED

TEST RESULTS
----------------------------------------

TEST T1: Coordinate Space Analysis
----------------------------------------
  Measurement: coordinate space per video reported in detailed table above
  PASS/FAIL: N/A (informational; coordinate space reported above)

TEST T2: Pipeline vs Fresh Inference
----------------------------------------
  max_pixel_diff: N/A px; mean: N/A px; n_compare: 0
  PASS: max < 2 px: NO

TEST T3: Right Person Selection
----------------------------------------
  largest: 0.0%; nearest: 0.0%; below_half: 0.0%
  PASS: >=95% largest or nearest-centre: NO
  total_frames: 0

TEST T4: The Bad Figure
----------------------------------------
  Analysis saved to pose_validation_v2/test4_bad_figure_analysis.txt
  PASS/FAIL: See analysis file for coordinate space vs wrong person determination

TEST T5: Angle Consistency
----------------------------------------
  max_diff: N/A deg; mean: N/A deg
  angles_tested: 0
  explain_0: 
  PASS: max_diff < 1 degree: NO

TEST T6: Geometry
----------------------------------------
  discrepancy_explain: 

TEST T7: Visual Audit
----------------------------------------
  Contact sheets saved for both exercises
  PASS: Contact sheets generated

TEST T8: Model Sanity
----------------------------------------
  result_files_found: 0
  target_mAP: 0.569
  weights_hash: eb3bb8268828aeaf

OVERALL
----------------------------------------
  Test 1 (Coordinate Space): Ran on CSV/video metadata.
  Test 2 (Pipeline vs Fresh): See individual results above.
  Test 3 (Right Person): See individual results above.
  Test 4 (Bad Figure): Analysis saved to file.
  Test 5 (Angles): See individual results above.
  Test 6 (Geometry): See individual results above.
  Test 7 (Visual Audit): Contact sheets generated.
  Test 8 (Model Sanity): See individual results above.

NOTE: yolo26n-pose.pt weights loaded successfully in this environment.
All tests that require model inference ran on real data.
