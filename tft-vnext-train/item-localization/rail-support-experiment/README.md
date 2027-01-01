# Learned item-rail per-slot support (experimental only)

This is a local classical geometry proposal experiment, after a caller has already supplied an approximate broad ROI for a straight item row/column and a noisy aggregate slot-size prior. It is not a standalone full-frame detector, item identity or inventory occupancy classifier. All outputs remain unreviewed geometric candidates, never verified geometry, ownership, or rail completeness. **No real assets or gameplay pixels used.**

## Approach
The previous lattice rejects low-contrast rails at its fixed minimum-edge threshold and can accept hidden positions on an incomplete rail. Here its same fit first proposes slots at relaxed min-edge=0; combine those ≤12 candidates with existing edge discovery ≤12 candidates. Extract 68 features per candidate, including route, normalized size/position, local texture/chroma, normal gradient peak/coverage, paired outer–border–inner contrast, relative luminance, and support across each of the four visible sides. Fit a 64-tree ExtraTrees classifier (depth 12, min leaf 5, balanced, seed 1927); label positives only when matching a generated, visible slot box at IoU≥0.5—no positives from unknown slots. Rank by support score, threshold, deterministic box NMS IoU>0.4, at most 12 returned. Classifier scores are synthetic labels only, not game-state probabilities. No weights distributed or fitted to real pixel data. Inference model is reproducibly fit by `fit()` inside evaluation.

## Frozen generated experiment
All source dependencies fetched/pinned from current main d5e9590653851cd210e7b2c1556f72c03187ddd4, pins enforced in evaluate_support.py (previous lattice blob 22c57c0604d47dbf900ab5d4e7fb1ef02680ab67). Existing ROI/size-hint derivation uses the union of noisy aggregate container hints and median noisy prior—not true slot boxes/count. New standard/degraded/control development, calibration and locked test seeds disjoint, declared in script. Older test families were not loaded. New degraded image generation randomizes blur, down/upsampling, contrast attenuation and JPEG. Additional directional blur/gamma family held out; controls newly randomized flat/clutter/single/incomplete rails. These are synthetic renderer families and not independent real capture sources. Metrics use existing one-to-one greedy visible slot IoU≥0.5, every unmatched candidate FP and unmatched visible reference FN; groups with no proposals counted explicitly. Per-group p50/p95 includes algorithm(s) for a caller already supplying ROI and size; no full-frame throughput, no model training time.

Fit 1911 positive/2658 negative candidate examples. Calibration cutoff selection only over .35,.45,.55,.65,.75,.85,.90: prioritize feasibility (degraded recall not more than 5pp below edge AND incomplete false positives fewer than prior lattice), then macro F1 on ordinary/degraded/single/incomplete groups. Selected threshold .55 with calibration feasibility true and macro F1 .929. Cutoff frozen before locked tests; no holdout tuning.

Reproduce in checkout: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B evaluate_support.py --out /tmp/rail-support-rerun.json`; tests `python -B -m unittest test_support`. Source-only/aggregate release; no raw images or model weights. Actual timings vary by CPU. Real Set19 accuracy unknown, experimental only, do not replace existing default pipeline.


## Locked results (new generated families, threshold .55)
| Split / method | TP | FP | FN | Recall | Precision | F1 | No-proposal groups | p95 ms/group |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Normal fixed | 170 | 276 | 112 | .603 | .381 | .467 | 0 | .029 |
| Normal edge | 241 | 624 | 41 | .855 | .279 | .420 | 0 | 7.259 |
| Normal prior lattice | 219 | 73 | 63 | .777 | .750 | .763 | 15 | 43.503 |
| Normal learned support | 266 | 79 | 16 | .943 | .771 | .848 | 1 | 92.385 |
| Degraded fixed | 166 | 244 | 103 | .617 | .405 | .489 | 0 | .039 |
| Degraded edge | 181 | 239 | 88 | .673 | .431 | .525 | 4 | 3.971 |
| Degraded prior lattice | 80 | 15 | 189 | .297 | .842 | .440 | 50 | 44.445 |
| Degraded learned support | 206 | 39 | 63 | .766 | .841 | .802 | 4 | 76.364 |
| Directional/gamma shift fixed | 103 | 155 | 57 | .644 | .399 | .493 | 0 | .027 |
| Directional/gamma shift edge | 97 | 147 | 63 | .606 | .398 | .480 | 7 | 4.045 |
| Directional/gamma shift prior | 22 | 1 | 138 | .138 | .957 | .240 | 46 | 37.971 |
| Directional/gamma shift learned support | 122 | 32 | 38 | .762 | .792 | .777 | 3 | 90.607 |

Controls are disjoint new generated groups: flat and clutter all 20 groups withheld by new candidate (0 FP); one-visible 10/10 matched, 0 FP; incomplete prior 16 TP/7 FP/4 FN, new learned support 19 TP/4 FP/1 FN. All false proposals count even on unavailable geometry; no partial/hidden slot is a positive target. The predeclared degraded recall and incomplete FP criteria both pass. Calibration reproducibly selects .55 on the rerun. Three focused tests pass. Per-group latency is substantially slower: learned p50/p95 normal 51.65/92.39 ms, degraded 38.56/76.36 ms, shift41.54/90.61 ms, before repeated groups or any full-frame pipeline. Runtime optimization and independent eligible real-data qualification remain open. **Keep isolated/experimental, not a default replacement**, especially because support still hallucinates four unavailable slots in ten incomplete controls. No error-rate guarantee in game footage.
