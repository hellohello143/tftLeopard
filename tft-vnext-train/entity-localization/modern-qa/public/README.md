# Current-set body localization: independent geometry stress test

This is a **candidate-only, research diagnostic**. Source previews are 1280×720 static images, not proof of native gameplay resolution, exact capture patch, or independent matches. Three official staged examples (22 coarse body boxes) and three December-context groups (24) are second-reviewed but incomplete, especially on cropped/occluded boards. There are no identity labels in this evaluation. Unmatched proposals are not necessarily true false positives; use **label-relative** metrics only.

| Geometry / fixed arm | Matched / 46 | Proposals | Label-relative precision | Recall | F1 | Warm p50 / p95 |
|---|---:|---:|---:|---:|---:|---:|
| 1280×720 heuristic | 8 | 73 | 0.110 | 0.174 | 0.134 | 234.5 / 519.3 ms |
| 1280×720 original learned-marker hybrid | 8 | 24 | 0.333 | 0.174 | 0.229 | 379.8 / 769.2 ms |
| 1280×720 optimized identical hybrid | 8 | 24 | 0.333 | 0.174 | 0.229 | 129.1 / 285.1 ms |
| 640×360 heuristic | 7 | 55 | 0.127 | 0.152 | 0.139 | 130.8 / 232.8 ms |
| 640×360 original learned-marker hybrid | 2 | 20 | 0.100 | 0.043 | 0.061 | 211.8 / 420.6 ms |
| 640×360 optimized identical hybrid | 2 | 20 | 0.100 | 0.043 | 0.061 | 49.9 / 96.7 ms |

All 12 source×geometry pairs produce **exact original-versus-optimized candidate parity**, including scores and half-open source pixel geometry. Native learned hybrid's matched boxes average center absolute offset 4.4px horizontal / 8.3px vertical; bottom edge absolute offset 23px. Optimization succeeds at preserving behavior while speeding it up, but behavior is poor for modern body localization. Half-size inference loses too many bodies. The existing production candidate adapter rejects both unvalidated non-square dimensions; the experimental code directly invoked the frozen implementations only for diagnosis.

## Protocol

- Verified all six source SHA-256s and all 46 crop RGB hashes against second visual review; kept only geometry, no identity labels, in the private reference.
- Freeze experimental model weights, code, scale, source membership, and scoring protocol before either predictor sees the source; neither predictor accepts reference data.
- Both geometries use aspect-preserving source coordinates; half-size uses RGB Lanczos, then exact ×2 projection. No 640×640 squashing.
- Maximum-cardinality one-to-one matches at IoU≥0.5, tie by overlap. Warm timings include resizing, proposal generation and source-coordinate mapping, no prediction cache.
- A five-test generated-fixture suite covers one-to-one matching, greedy counterexample, empty proposals, threshold rejection, and invariant scale projection.
- [Aggregate results](aggregate.json) provide separate staged and December-context metrics, no source identities, private data or annotations.

## Design for the next localization experiment

Do not retune the old thresholds or ROI offsets from these six now-seen examples. Build an additive, unpromoted multi-resolution geometry candidate lane:

1. **Resolution-aware marker detector.** Use an original procedural generator producing 1280×720, 1920×1080, 640×360 and square frames with independent train/calibration/test seeds, multiple marker fill widths, perspective depth rows, green/red/neutral bars, empty backing, armor and segmented bars, partial bars, foreground effects, JPEG/resize modes and realistic UI-like decoys. Train a slim classifier on normalized geometry/features with explicit pixel-scale context rather than absolute width/height alone. Compare marker-relative vs viewport-relative context bands.
2. **Marker-independent body proposal lane.** Train a compact class-agnostic detector on original procedural articulated shapes and/or newly authorized, exhaustive current-set body annotations. Include bodies with hidden/no health bars, overlap, oversized bodies, spectators/decorations, bench placements and large editorial crops. An unverified source shape or overlay should abstain rather than be forced into a board geometry.
3. **Separate detection and identity.** Fuse candidate boxes only by source-space overlap and independent marker/body evidence. No unit names, count or board occupancy from a proposal, no identity calibration from the 46 coarse boxes. Keep body boxes with source digest, half-open coordinates, scene/visibility and uncertainty. A reference identity matcher consumes only reviewed candidate bodies and remains separate from detection.
4. **Runtime:** use spatial gating supported by independent viewport/scene evidence, then dense vectorized/compiled features only on relevant candidate regions, not all frame colors. Measure full-frame proposal and identity costs separately; no cache hit or fast reject as qualified speed.
5. **Evaluation:** lock new creator/game-disjoint exhaustive annotations with separate current patch verification, calibrated marker-free/body-present categories and explicit ambiguous/occluded instances. Report IoU 0.5 and 0.75 precision/recall/F1, candidate coverage, hidden/decoration false accepts, scene failure, per-depth/aspect/crop, and warmed p50/p95. Do not claim deployable performance from synthetic or this diagnostic cohort.

All real preview imagery remained private; training and redistribution were not authorized.
