# Exact batched item-rail support features (experimental)
This additive experiment accelerates the existing learned geometric support model, without changing proposal generation, inputs, threshold, model, NMS, or label semantics. It remains a caller-hinted broad item-container ROI plus approximate size route, not a full-frame detector. No item identity, ownership or completeness. No game pixels or model weights in source.
## Mechanism
The prior scalar extractor creates a 36×36 RGB context per proposal and evaluates 68 local geometric support features. This version calls the same `_resize_context` and stacks at most 24 proposals into a contiguous N×36×36×3 float32 tensor, vectorizes statistics across the batch, preserves per-side orientation/reduction order, and retains float64 aggregation for strength/outline (the original converts each of these scalars to Python float before reducing). Actual ordered candidate records, float32 input bits, probability bits, and selected JSON-equivalent rows must be exact at every measured warm/repeated invocation. No numerical tolerance or threshold changes. The context tensor for 24 proposals is 373,248 bytes, excluding temporary arrays and model state; this is not measured peak resident memory.
## Qualification design
New generated scene families frozen before the run: normal challenge 1961000..1961011, degraded 1962000..1962011, directional/gamma 1963000..1963011, controls 1964000..1964023 (flat/clutter/single/incomplete 6 each). Original synthetic model trained only on the older original development split; .55 fixed cutoff. No tuning on archived or fresh validation. All required source files verified at main 04d7d93429788e71de89a20a9587ab6ff8a87d5a; support.py blob b6010da8d2462e0926a806de40c9ca9c55bbbd77 and evaluate_support.py blob 3e8ebefbdaeb97adfa6e5f001e998c8e03c614ff, checked at runtime; the latter pins its own localizer and generator dependencies.
One warm paired invocation per hinted frame; three alternating timed pairs, mediating repeats per frame and group. Group timing includes proposal generation, feature extraction, classifier/NMS. Hinted-frame time includes all caller-provided ROI/size groups in the generated frame; does not include detection of ROIs, synthesis, model fit, or other HUD/board features. Shared CPU load can change latency. Independent generated feature regression contains 384 randomized input proposals, plus padding/empty controls, exact in all. Operating as a separate optional experimental implementation; no full-frame game or human accuracy or current-game qualification claim.
Run `python -B -m unittest test_batch`; `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B evaluate_batch.py --out new-batch-run.json`. Source-only metrics; no model weights.


## Measured result
60 fresh hinted frames, 186 groups, 1,938 ordered proposal rows; all feature and probability bytes and selected-output records exactly unchanged on warmup and all three measured pairs (7,752 proposal instances per implementation). 172 of 180 timed hinted-frame pairs favored batch.

| Generated family | Unchanged TP / FP / FN | Group p50/p95 baseline → batch, ms | Hinted frame p50/p95 baseline → batch, ms | Paired wins |
|---|---:|---|---|---:|
| Normal | 154 / 34 / 7 | 48.59 / 72.65 → 27.97 / 48.24 | 204.57 / 303.43 → 124.47 / 180.00 | 35/36 |
| Degraded | 128 / 30 / 36 | 28.88 / 57.92 → 21.04 / 49.66 | 142.90 / 240.79 → 117.70 / 163.34 | 31/36 |
| Directional/gamma shift | 123 / 27 / 44 | 41.30 / 82.91 → 28.93 / 57.69 | 224.02 / 356.24 → 152.95 / 219.20 | 36/36 |
| Flat | 0 / 0 / 0 | 34.38 / 44.81 → 27.02 / 35.87 | 34.38 / 44.81 → 27.03 / 35.87 | 17/18 |
| Clutter | 0 / 0 / 0 | 46.44 / 61.70 → 26.65 / 30.30 | 46.44 / 61.70 → 26.65 / 30.30 | 18/18 |
| Single visible | 6 / 0 / 0 | 51.15 / 62.44 → 28.43 / 33.95 | 51.16 / 62.44 → 28.43 / 33.95 | 18/18 |
| Incomplete | 11 / 2 / 1 | 49.39 / 55.63 → 29.75 / 33.39 | 49.39 / 55.63 → 29.75 / 33.39 | 17/18 |

All six flat and six clutter groups still abstain, degraded has four no-proposal groups, shift three. Candidate-stage group p50 normal 43.63→22.62ms; model/NMS p50 4.91→4.96ms. A separate development microtest with 24 precomputed proposals measured 47.56→14.15ms medians for extraction, distinct from end-to-end hinted-group timing. Observed maximum 22 candidates (342,144 context bytes, excluding temporary arrays). Three regression tests passed. **Retain the optional experimental batch route.** Even the hinted-frame p95 remains 163–219ms on these multi-group families; the broader full-frame target and real Set19 accuracy are not met or qualified by this run.
