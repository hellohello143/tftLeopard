# Exact hinted-frame-wide model scoring (experimental)

Separate opt-in runtime candidate for the synthetic learned rail-support model. Caller supplies an approximate broad container region and noisy approximate slot size for each group. No upstream detection/recognition, item identity, occupancy, owner linkage or complete geometry claim.

## Mechanism
Existing current experimental route already batches features within each group and vectorizes the rail lattice. The scalar model invocation remains one ExtraTrees predict_proba call per nonempty candidate group. This variant buffers whole groups of 68-float32 feature rows, up to 256 candidate rows per call, concatenates the model input, splits the returned probability vector exactly by original group sizes, and calls the existing independent per-group NMS with the same order/cutoff .55. Empty groups are explicit and make no score call. A single oversized group is segmented for scoring, all results rejoined before that group's selection. The capped concatenated features array is at most 256*68*4 = 69,632 bytes, excluding input matrices, score arrays, ensemble internals and retained parity/report rows; not measured peak memory. The benchmark retains feature/probability matrices in both arms for exact checking.

Source dependency main 205993eb4a2c95f315b7a59557988562c2369300 (verified vector lattice ab808bb690a7d3637ad5297d586f10bd6c4dc167, prior evaluation1e7dbd96be9ce64ffe10ae0acdf536476deebfc9; exact dependency pins include original support and batched features). Same original generated-only fit and cutoff; no external or real pixel input, no archived holdout tuning. New synthetic normal 1991000..1991011, degraded1992000..1992011, directional/gamma1993000..1993011, 24 fresh controls1994000..1994023. Separate duplicated hint stress seeds1995000..1995001 deliberately repeat legitimate hint workload for >cap scoring throughput, not independent accuracy samples.

Parity: exact ordered candidate metadata, feature and probability bytes, and selected per-group rows checked at warmup plus three alternating paired invocations for each hinted frame. One warm pair excluded from timing. Frame p50/p95 includes vector lattice, batched feature extraction, concatenation, scoring and per-group selection across all supplied groups; excludes source acquisition, ROI inference and other game-model tasks. Call counts are from one warm run per frame (repeat counts checked equal). Shared CPU timing variability. No claim of full-frame gameplay accuracy/latency or a default replacement. Reproduce with `python -B -m unittest test_score_frame` and `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B evaluate_frame.py --out new-frame-run.json`. No weights distributed; fit from generated dev controls.


## Locked results
60 fresh generated hinted frames, 183 groups, 1,922 proposals; exact candidate metadata, feature and model-score bytes, and selected per-group predictions across warmup and all 3 timed pairs (7,688 compared proposal instances per implementation). One inference call per scored group becomes up to 256 scored feature rows per call. In these 60 frames model calls drop from 183 to 60.

| Family | Same TP/FP/FN | Calls groupwise→frame batch | Hinted-frame p50/p95 baseline→new ms | Pair wins |
|---|---:|---:|---|---:|
| Normal |153/39/7|49→12|109.05/158.78→103.31/149.84|30/36|
| Degraded |121/18/43|57→12|93.94/159.24→83.00/127.85|31/36|
| Directional/gamma shift |108/29/48|53→12|84.00/153.89→68.62/134.12|30/36|
| Flat |0/0/0|6→6|19.80/24.84→19.40/23.66|9/18|
| Clutter |0/0/0|6→6|24.12/29.08→24.43/31.30|7/18|
| Single |6/0/0|6→6|22.83/24.98→23.20/26.03|6/18|
| Incomplete |12/1/0|6→6|24.38/27.42→24.78/27.79|11/18|

Multi-group paired median timing ratios .881/.874/.851 with 91/108 wins; single-group controls 33/72 wins (mixed, no meaningful gain). All flat/clutter groups still abstain; 7 degraded and 6 shift groups have no proposals. Separate duplicated-hint throughput/cap stress: two frames repeating the same legitimate ROI queries, 120 groups, 1,120 proposals, no accuracy denominator; one frame had 620 rows, large enough to require chunks. Exact unchanged outputs, 120→5 model calls, p50 1477.06→1083.54ms and p95 1769.47→1216.55ms, 6/6 pair wins. Small sample stress latency only, not an accuracy claim.
**Keep optional for caller frames with multiple groups; for single groups use existing groupwise route.** This experiment captures a meaningful reduction in multi-group model invocation overhead; single-group route has no reason to concatenate and mixed timings show that. Even multi-group hinted-frame p95 remains 128–150ms, so the real full-frame target is not established. Four group-boundary/overflow/empty/selection unit tests pass. No current-game model accuracy claim.
