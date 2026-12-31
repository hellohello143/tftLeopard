# Body center-grid representability

A source-bound retrospective label-representability audit only. The 108 selected earlier diagnostic boxes across ten 640×360 frames were not used for training or inference. Source and annotated crop hashes matched. The current v2 Faster R-CNN MobileNetV3 FPN's feature and anchor geometry was inspected on a generated zero tensor with untrained parameters, not on screenshots.

| Hypothetical native center stride | Colliding boxes / 108 | Center-only midpoint ≤8 px / 108 | p95 midpoint error, two cohorts (px) |
|---|---:|---:|---:|
| 4 | 0 | 108 | 2.28 / 2.50 |
| 8 | 0 | 108 | 4.63 / 4.67 |
| 16 | 0 | 77 | 9.50 / 9.61 |
| 32 | 8 | 12 | 19.14 / 19.13 |
| 64 | 53 | 1 | 40.40 / 39.93 |

Floor-center encoding + fractional offset mathematically reconstructs noncolliding ground-truth centers to floating-point precision; this is merely geometry, not a learned head achieving perfect localization. There were **no** collisions at native stride16 or below across these partial labels. Therefore a stride4 head is not justified by collision pressure in these sources. Stride8 + offset is a reasonable future baseline when genuine supervised data arrive; its capacity in crowded unseen scenes still needs testing.

## Current actual v2 geometry

Pinned Torch 2.6.0 CPU/TorchVision 0.21.0 CPU. Default min640/max1280 transforms 640×360 to 1137×640 and pads to 1152×640. Feature maps 0 and 1 are both 36×20 (padded stride32); pool is 18×10 (stride64). They expose **24,300** anchors, with anchor size list 32/64/128/256/512 and aspect ratios .5,1,2 on every level. At the actual transformed lattice, a hypothetical single-slot center head has zero collisions at stride32 and 8 colliding selected boxes at stride64; midpoint-only hits ≤8 native pixels are 57/108 and 16/108 respectively. This does not describe actual RPN classification or regression; multiple anchors per cell can represent more than a single center.

| Set | Static anchor IoU ≥.50 | ≥.70 | Median best static IoU |
|---|---:|---:|---:|
| Varied arena (58 refs) | 36 | 4 | .5545 |
| Comparison (50 refs) | 32 | 5 | .5428 |

Across both sets, medium size boxes (minimum native dimension 16 to under24px) had ≥.50 static-anchor IoU for 16/40 vs 52/68 for ≥24px boxes. Zero selected boxes had a minimum dimension under16px, an important coverage gap. Bench in the arena review had ≥.50 for 4/8 and ≥.70 for 0/8. Only eight selected boxes had a reviewed neighbor center within24px, all from the varied-arena set. These are partial geometry subsets, not true density/occupancy or exhaustive actor inventories. In particular RPN allows best-anchor forced positives and learned offsets; static-anchor IoU is not a model accuracy ceiling.

## Recommendation

Do not build another untrained center head just to produce a new experiment. The dominant observed old heuristic failure is candidate-center placement; target collisions at stride8/16 are not established as causal. Current coarse FPN lattice and poorer static small-box anchor fit justify an additive supervised ablation **after** authorized exhaustive native annotation exists: frozen current MobileNetV3 FPN vs a real stride8 feature map with class-agnostic center heatmap + cell offsets and width/height regression, matching source partitions and same compute/latency budget. Consider stride4 only when a representative small/crowded held-out set reveals real collision or resolution loss. Compare localization recall/precision, center error, crowding/scale and board/bench slices, calibrated abstentions, p95 end-to-end speed. Never inject ground-truth geometry at inference. Unknown regions and empty scenes require proper source review.

Run python -m unittest -v test_targets; python audit.py. The reproducible audit requires the pinned sibling v2 detector and exact private frozen sources/references; only aggregate output, code and generated geometry tests are allowlisted. No checkpoint, source imagery, source rows or raw predictions included.
