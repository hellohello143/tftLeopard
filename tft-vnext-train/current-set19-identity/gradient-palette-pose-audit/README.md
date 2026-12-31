# Fixed palette + masked spatial gradient: negative exploratory pose result

Following the negative resolution-bucket experiment, we predeclared a distinct paired test: keep the existing exact palette retrieval descriptor and add one **fixed** lightweight spatial-gradient representation. This is a new experimental pose assignment/seed on the same disclosed canonical 3D asset bank, **not** fresh independent gameplay or an independently new source family. No independently verified current-patch actual body identity crop corpus was available. No tactical recommendation, training, live use, actual identity or qualification claim.

Baseline uses the existing 40×40 masked palette/color/spatial descriptor (137 dimensions). Candidate concatenates exactly the baseline descriptor with a fixed 128-dim unsigned luminance gradient histogram (8 bins ×4×4 spatial cells), using the existing central/border-color contrast mask (not oracle foreground labels). Coefficients 0.8 palette / 0.6 gradient with L2 normalization were frozen before scoring. No ANN, learned model, screenshot adaptation, or parameter search beyond predeclared dev acceptance score/gap thresholds. Same exact gallery exemplars, native synthetic query pixels, exact classwise max cosine and best different-class runner-up per arm. Both uniformly render references at 40px. Valid support and class distinction enforced by the previously tested exact Bank. Zero gradient returns a zero auxiliary vector, not fabricated orientation.

New pose roles: gallery bind180/idle225, dev gallery attack210, locked heldout idle280, different from previous resolution audit's gallery bind0/idle45, dev idle15 and locked attack205. These poses were present in the prior disclosed dense render bank; do not call them globally novel data. All source GLB/render manifest, render-byte/dimension and exact four usable pose selections were pinned before descriptor evaluation. Select same two gallery views per class; three known and one dev OOV canonical class excluded before scores due insufficient required pose/quality. 75 known IDs (150 gallery refs/arm), seven dev hard OOV IDs, eight locked hard OOV IDs disjoint from each other and from gallery. Controlled aspect-preserving 24/32/48px native crops with deterministic fresh dev/test noise/color/jitter. 225 correlated known cases; 21 dev /24 locked hard-OOV cases. Private selection and threshold receipts were frozen before locked scoring. No tuning on prior locked attack results.

Per-arm gate calibrated on predeclared dev score/gap grid independently: .90/.05 palette, .75/.10 palette+gradient, maximizing known correct accepted/all known subject to ≤5% hard-OOV false acceptance. Neither achieved ≥95% known accept target in dev. Frozen test results:

| Locked generated identity metric | Palette | Palette + gradient |
|---|---:|---:|
| Known top-1 | 134 / 225 | 123 / 225 |
| Known top-3 | 170 / 225 | 161 / 225 |
| Correct accepted/all known | 35 / 225 | 9 / 225 |
| Wrong known accepted | 1 | 0 |
| Known withheld | 189 | 216 |
| Hard OOV false accepted | 0 / 24 | 0 / 24 |
| Feature dimensions | 137 | 265 |
| Feature matrix bytes | 82,200 | 159,000 |
| Warm CPU decoded crop descriptor + exact lookup p50 | 1.165 ms | 1.758 ms |
| Warm CPU p95 | 4.601 ms | 6.396 ms |

29 correct acceptances lost vs three gained; wrong-known accept removed but candidate also withholds many previously correct. Top-1 gained 13 and lost 24. All 24 hard unknown cases withheld by both; this small generated denominator does not prove safety or confidence calibration. Per-raster-size results are in the aggregate: fewer known correct accepted at all 24/32/48px sizes. 498 rotated warm calls per already-decoded case per arm, same process/inputs/banks, no image/detector/video decode, timing excludes source loading and bank construction. These are one shared CPU diagnostic run, not an independent frame-speed estimate.

**Decision: reject fixed masked-gradient fusion under this protocol; keep existing palette unchanged.** Both arms fail the 95/5 generated pilot target, candidate degrades locked coverage and lookup speed/storage. No post hoc weight/threshold adjustment on locked outcomes. More genuinely novel feature comparisons need a new predeclared source/pose split or separately authorized independently labeled current footage. Four generated tests verify zero-gradient behavior, finite normalized orientation sensitivity, exact fixed baseline vector concatenation, and excluded prior locked pose; the paired exact Bank has its own four passing contract tests in the dependency experiment.

This directory is source/protocol/tests/public aggregate only. Reproduction requires the existing local authorized private render/source assets, fixed predecessor helpers and the exact protocol pins. Rerun in a fresh authorized private workspace; outputs refuse overwrite. No raw model imagery, features or weights, canonical class-level or per-case output are included.
