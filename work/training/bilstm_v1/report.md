# Exercise classification from pose sequences

Model: 2-layer bidirectional LSTM, hidden 128, window 64 frames, stride 16.

Classes: 22. Chance accuracy is 4.5 percent.

Split is by video, so no window from a test clip was ever seen in training. Video accuracy averages the window predictions across a clip, which is what deployment would do.

## Test set

- Window accuracy: **67.2%**
- Video accuracy: **75.8%**
- Macro F1: **0.668**

## Per class

| Class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| barbell_biceps_curl | 38 | 0.33 | 0.63 | 0.44 |
| bench_press | 49 | 0.45 | 0.35 | 0.39 |
| chest_fly_machine | 37 | 0.80 | 0.76 | 0.78 |
| deadlift | 52 | 0.68 | 0.48 | 0.56 |
| decline_bench_press | 50 | 0.77 | 0.40 | 0.53 |
| hammer_curl | 71 | 0.60 | 0.34 | 0.43 |
| hip_thrust | 22 | 0.88 | 1.00 | 0.94 |
| incline_bench_press | 11 | 0.54 | 0.64 | 0.58 |
| lat_pulldown | 28 | 0.77 | 0.86 | 0.81 |
| lateral_raise | 34 | 0.74 | 0.82 | 0.78 |
| leg_extension | 36 | 0.83 | 0.97 | 0.90 |
| leg_raises | 50 | 0.87 | 0.90 | 0.88 |
| plank | 117 | 0.95 | 0.85 | 0.90 |
| pull_up | 40 | 0.67 | 0.88 | 0.76 |
| push_up | 19 | 0.50 | 0.68 | 0.58 |
| romanian_deadlift | 24 | 0.36 | 0.79 | 0.49 |
| russian_twist | 23 | 0.91 | 0.91 | 0.91 |
| shoulder_press | 23 | 0.91 | 0.91 | 0.91 |
| squat | 40 | 0.89 | 0.62 | 0.74 |
| t_bar_row | 38 | 0.37 | 0.37 | 0.37 |
| tricep_dips | 28 | 0.63 | 0.43 | 0.51 |
| tricep_pushdown | 27 | 0.43 | 0.67 | 0.52 |

## Training

- Epochs run: 40
- Best validation macro F1: 0.727 at epoch 19
- Final training loss: 0.0014
- Final validation loss: 2.1171

## Comparison with the single-frame VLM

Qwen2-VL classified the same exercise set from one skeleton overlay frame at 44.7 percent. A single frame cannot separate movements that differ only in their trajectory, which is why the architecture does not rely on the VLM for exercise identity. The figures above are the temporal alternative.