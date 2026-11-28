# Limitation probes: camera floor and trunk-lean attribution

These are additive experiments. The validated artifacts under `work/form_model`
were not changed.

## 1. Viewpoint gating sweep (lat pulldown)

`train_form_oneclass.py --min-frontality <value>`, all other defaults unchanged.

| min-frontality | good reps | fault reps | control reps | held-out good FPR | detection | control flag rate | margin | direction-correct attribution |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.20 | 74 | 14 | 6 | 18.8% | 85.7% (12/14) | 66.7% | 19.1% | 3/9 |
| **0.30 (validated)** | **59** | **11** | **6** | **16.7%** | **90.9% (10/11)** | **50.0% (3/6)** | **40.9%** | **0/10** |
| 0.50 | 41 | 6 | 0 | 66.7% | 100% (6/6) | n/a | n/a | 2/6 |
| 0.70 | too few good reps | – | – | – | – | – | – | – |

**Conclusion:** gating cannot remove the camera floor. Loosening to 0.20
improves directional attribution but raises the control flag rate to 66.7%.
Tightening to 0.50 removes the control group entirely and breaks FPR
calibration (66.7% on held-out good). The validated 0.30 setting has the best
detection-minus-control margin.

## 2. Feature-subset probe

`feature_subset_probe.py`, same split, gates and threshold rule as the main
script. Full row reproduces the validated result exactly.

### Lat pulldown

| subset | detection | control flag rate | margin | AUC | flagged insufficient | correct direction |
|---|---:|---:|---:|---:|---:|---:|
| full (10 features) | 90.9% (10/11) | 50.0% (3/6) | 40.9% | 0.848 | 10 | 0 |
| no timing (7) | 54.5% (6/11) | 16.7% (1/6) | 37.9% | 0.818 | 6 | 3 |
| angles only (7) | 54.5% (6/11) | 16.7% (1/6) | 37.9% | 0.818 | 6 | 3 |
| trunk + ROM (6) | 54.5% (6/11) | 16.7% (1/6) | 37.9% | 0.818 | 6 | 3 |
| no trunk (7) | 90.9% (10/11) | 50.0% (3/6) | 40.9% | 0.848 | 10 | 0 |

### Barbell biceps curl

No `not_measurable` control reps exist for curl, so the floor cannot be
measured from this data.

| subset | detection | held-out good FPR | AUC |
|---|---:|---:|---:|
| full (10) | 72.7% (8/11) | 11.5% | 0.941 |
| no timing (7) | 90.9% (10/11) | 0.0% | 1.000 |
| no trunk (7) | 100% (11/11) | 11.5% | 0.927 |

## What this means

1. **The camera floor is mostly a timing/velocity effect.** Removing
   `duration_s`, `tempo_ratio` and `peak_velocity_dps` cuts the lat control flag
   rate from 3/6 to 1/6. That is a real, measured source of the ~48% floor.
2. **It is not a free fix.** The same change cuts lat detection from 10/11 to
   6/11, so the detection-minus-control margin falls slightly (0.409 to 0.379).
   A lower floor is bought with lower sensitivity.
3. **Trunk features do not drive detection.** Removing all trunk features leaves
   lat detection and control rates unchanged. The model catches these reps via
   flexion, extension, tempo and velocity, which is exactly why the trunk-lean
   attribution fails.
4. **Attribution improves only on a smaller flagged set.** A timing-free model
   gets 3/6 direction-correct attributions, but only flags 6 of 11 faults.
   This is a sensitivity/precision trade-off, not validated attribution.
5. **Curl numbers must not be over-read.** The no-timing and no-trunk rows look
   better, but there is no control group and only 11 fault reps; they are
   hypotheses for same-conditions data, not reportable results.

## 3. Why a signed trunk angle is not a quick fix

Good lat-pulldown reps (`n = 59`, after the validated gates) have
`trunk_lean_mean_deg` median **5.86°**, p5 **0.66°**, p95 **22.9°**. The
insufficient-lean fault reps range from **2.51° to 18.02°** — all inside the
good band. There is no threshold, signed or unsigned, that separates them on
this metric with the current footage.

A signed angle would also need a consistent left/right convention across
cameras. Good and fault videos come from different cameras, and the same
camera floor that inflates the control flag rate can flip the sign. That is
why this needs same-conditions recordings rather than a code-only change.

## Recommended use

- Keep the full-feature model for the headline detection claim.
- Report the timing-free model as an explicit sensitivity/floor probe, never as
  a replacement for the validated detector.
- Treat "detection validated, attribution not" as unchanged. The new evidence
  strengthens it: the very features that lower the camera floor also suppress
  trunk-based explanations.
- Closing both gaps requires same-camera, same-performer, same-lighting
  reference and test recordings, plus a signed trunk-lean signal and more
  labelled faults per direction.
