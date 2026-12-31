# Generated V2 development diagnosis and single decoder ablation

The previous common generated learned V2 regression was investigated **only on its training and calibration split; old locked labels, images and predictions were not read**. Exact immutable V2 raw decode parity verified with slot/cell trace. At the old common calibration selected threshold .50, 15 TP/4 FP/4 FN; every admitted proposal came from slot0, and three of the four false candidates overlap a reference at IoU≥.50 (duplicate-like). Auxiliary slots had no admitted candidates. Aggregate unnormalized focal negative sums on old common calibration: slot0 1.026, auxiliary slots .014/.008/.011; this is posttraining descriptive evidence, not a causal loss analysis. Existing common training 57 TP/0 FP; old crowd calibration 36/11/9 across all slots. The bottleneck was not simply auxiliary slot false detections.

After observing dev diagnosis, froze **one** candidate decoder change: independent 3×3 spatial peak filter within each slot (like V1), same network/weights, no cross-slot suppression, no class/owner/cell inference. Old generated calibration checks: common 15 TP unchanged, FP4→1; crowd 36 TP unchanged, FP11→9. Raw cap100 matches and train threshold counts unchanged. No old locked inspection or tuning. The new split test was independently generated before opening its heldout labels, new seed families using the same procedural shape generator, 32/12/16 frames per cohort; actual V2 training seed20261231, 160 updates, batch2, LR .001, CPU2. Both decoder variants use the exact same new checkpoint per cohort and distinct calibration receipts pinning model/checkpoint, source seal, variant code hash and thresholds before opening new locked. All procedural, no game sources; no actual accuracy claim.

## Fresh generated learned detection outcomes

| Cohort | Raw slot vs same-slot peak | TP/FP/FN | F1 | AP50/AP75 |
|---|---|---|---:|---|
| Common (21 locked boxes) | Original .50 | 19/9/2 | .776 | .856/.000 |
| Common | Peak .50 | 18/2/3 | .878 | .800/.000 |
| Crowded (60 locked boxes) | Original .50 | 47/8/13 | .817 | .802/.134 |
| Crowded | Peak .50 | 47/8/13 | .817 | .783/.134 |

All four empty locked frames per cohort had zero false regions under either variant. Peak improves threshold F1 in common by suppressing seven false candidates, but also loses a matched target on this new generated split and AP50 declines in both. Consequently strict no-target-loss objective is not met. **Do not promote.** New independent generated evaluation reveals exactly the risk of same-slot local peak suppression on adjacent true bodies, while allowing distinct slots at the same cell. No further tuning on these heldout data; no real accuracy.

Matched generated noise raster common trained checkpoint, CPU2 threads, ten warmed calls per variant: 1152×640 median/p95 raw35.259/35.823ms vs peak32.177/33.916; 1280×720 raw44.002/59.826 vs peak38.295/90.967. Same raw cap100, same forward network, geometry-only candidate path, shared CPU; mixed tail timing does not demonstrate overall performance. No gameplay throughput.

Four generated unit checks verify exact raw decoder parity, independent same-cell slot survival, explicit adjacent same-slot suppression tradeoff and native padding; actual source train/calibration reruns and new sealed comparison completed. Reproduce python -B -m unittest -v test_peak; python -B diagnose.py [prior generated comparison root] --include-peak-dev; python -B fresh_compare.py [fresh private output directory]. Code+aggregate generated results only. No private images, models, detailed per-frame predictions or source receipts published. Existing V1/V2 baselines and defaults unchanged.
