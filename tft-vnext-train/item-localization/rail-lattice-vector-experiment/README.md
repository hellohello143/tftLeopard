# Exact vectorized rail-lattice hypothesis search (experimental)

Adds an optional experimental implementation behind the existing generated-only item rail support route. Same trained model, .55 score cutoff, batched feature extractor, fixed ROI/noisy size prior, and candidate/NMS semantics. It remains a local caller-hinted geometry candidate, no item identity, ownership, occupancy, rail completeness, or current full-frame recognition claim. No external or real pixels used.

## Mechanism and exactness
Existing lattice computes edge-integral maps at every candidate slot width, then tests possible equal-spacing pitch/count hypotheses. The candidate uses broadcast coordinate arrays instead of duplicate mesh grids and concatenates groups of hypotheses with the same number of predicted slots, ensuring the original last-axis mean has exactly the same reduction length. Batches are bounded to ~524288 values: float64 hypothesis array ~4 MiB plus fit, index, other intermediates; not measured peak memory. Single oversized hypothesis remains baseline-size, single-hypothesis chunks use original scalar path. Winner tie behavior: original first pitch/count hypothesis wins across equal maxima; within that hypothesis original row-major argmax wins. Smaller-width outer-loop ties remain strict >. No score threshold or geometric assumptions changed.

Pinned current main 2f17dd40c98be7618a4bfc9de5fd274dce7cb125, prior lattice 22c57c0604d47dbf900ab5d4e7fb1ef02680ab67, prior batch b3ef3544b93b99b61dad3b4560b16cd81dda5102, support b6010da8d2462e0926a806de40c9ca9c55bbbd77, support evaluation3e8ebefbdaeb97adfa6e5f001e998c8e03c614ff. Source support eval itself enforces generator and underlying comparator pins. Fresh generated-only families frozen before actual runtime test: normal 1981000..1981007, degraded 1982000..1982007, directional/gamma 1983000..1983007, 24 fresh flat/clutter/single/incomplete controls 1984000..1984023 (6 each). Prior test families not used; no fitting except the original reproducible synthetic development model. Model threshold fixed .55. Actual full-model group run uses same published batched support path for both, varying only lattice search implementation. Exact prior returned candidate records/order/scores, candidate union, input feature bits, prediction score bits and selected output checked each warm/repeated comparison; 3 alternating paired timings per hinted frame, including all groups supplied by common approximate hints. Group/hinted-frame time includes proposal generation, feature batch, classifier and NMS; no upstream ROI detection, frame acquisition or other game model stages. Shared CPU noise; no current-game accuracy guarantee.

Run `python -B -m unittest test_vector` (3 tests incl 180 varied random/flat pairs, caps, tie and boundary controls); `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B evaluate_vector.py --out new-vector-run.json`. Test-only source/results, no model weights. Existing default remains untouched.


## Results (same fresh generated frames and timings paired)
48 fresh hinted frames, 131 groups, 1,442 proposal rows; all original prior lattice candidate records, candidate union, full feature and score bytes, and selected outputs were exact on warmup and all three paired repetitions (5,768 proposal instances per implementation). 124/144 timed hinted-frame pairs favored vectorization. All family medians improve; single/incomplete controls have noisier paired wins and absolute p95s. The normal hinted-frame tail is noisy, so median and per-pair win count matter more than the isolated p95 change.

| Family | Same TP/FP/FN | Lattice group p50 baseline→new ms | Whole group p50/p95 baseline→new ms | All hinted groups/frame p50/p95 baseline→new ms | paired wins |
|---|---:|---|---|---|---:|
| Normal |108/31/6|15.09→10.63|33.88/83.57→28.66/48.06|160.27/332.85→135.56/175.50|24/24|
| Degraded |81/19/21|16.13→10.83|27.07/53.35→23.68/37.54|151.08/190.24→118.42/151.88|23/24|
| Directional/gamma shift |87/18/25|15.13→10.43|30.99/82.81→25.15/61.11|128.86/382.90→100.39/294.21|23/24|
| Flat |0/0/0|26.77→16.34|48.58/56.83→31.61/40.85|48.58/56.83→31.61/40.85|16/18|
| Clutter |0/0/0|15.13→12.22|41.13/52.14→32.20/51.37|41.14/52.14→32.20/51.38|14/18|
| Single |5/0/1|24.10→17.22|52.19/65.30→45.09/64.65|52.20/65.31→45.10/64.66|11/18|
| Incomplete |12/1/0|19.57→14.85|42.35/68.68→37.89/57.63|42.35/68.68→37.89/57.63|13/18|

All flat/clutter groups withheld, normal 0 no-proposal groups, degraded2, shift1, single1, incomplete0. Max observed candidate context array 373,248 bytes separately from lattice temporaries. Unlike isolated microbenchmarks, these timings include exact current batched classifier and candidate selection. Keep experimental route only: real accuracy qualification unavailable, and even hinted-frame p95 stays >100ms in all multi-group families. No claim of a default model speed or full-frame qualification.
