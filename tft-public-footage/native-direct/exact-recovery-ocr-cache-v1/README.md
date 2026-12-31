# Rejected experiment: defer native640 OCR cache until dim recovery

**Not a supported predictor or a default.** The frozen dim recovery already performs zero, one or two brightness-transform calls after its ordinary stage-track pass. This experiment only enables the existing exact frame cache after that transform successfully returns, preserving all frozen decisions and read evidence. An isolated function binding intercepts that one transform in a fresh dedicated process; original source and historical workers are unchanged. Before recovery, the reader executes without RGB key conversion/storage. The original frame-scope memory limits, exact pixel identity and failure/reset semantics remain unchanged. The opt-in all-frame adapter is the prior separately published candidate.

Two independent, six-permutation balanced timing runs on the **same seven retained diagnostic stills** (four groups; one repeated-input-heavy still) produced identical full nested output records excluding elapsed timing, and identical logical read counts. Each arm had 42 timed CPU calls on decoded pixels. In both runs the 558 logical reads used 558 uncached, 390 all-frame-cache, and 474 recovery-only physical reader executions. The late activation loses half the all-frame cache hits (84 instead of 168). Existing recovery was triggered on two sources, not triggered on five; only one source contained any exact repeats.

| Run | Mode | Warm median ms | Warm p95 ms |
| --- | --- | ---: | ---: |
| 1 | Uncached | 94.796 | 545.101 |
| 1 | All-frame | 95.827 | 391.656 |
| 1 | Recovery-only | 116.783 | 514.429 |
| 2 | Uncached | 102.401 | 677.449 |
| 2 | All-frame | 108.729 | 444.910 |
| 2 | Recovery-only | 110.714 | 502.111 |

Recovery-only had slower overall median than either comparison in both runs. In five no-recovery sources, it avoids cache-key computation by construction, but median performance varied (87.172→86.822 and 81.545→98.762 vs uncached); no reliable real-world gain was established. On the single repeat-heavy source, all-frame median beat recovery-only in both runs. Preserve the original default; this boundary is not a successful net improvement. The JSON aggregates include stratified timings and exact counts, not source identities or rows. These tiny retained regression experiments do not measure population latency or independent HUD accuracy.

## Reproduce the negative result

This directory is archival experiment code only. Run python -m unittest -q test_recovery (six generated tests including no key computation before recovery, transform failure, frame reset, repeated recovery transform and no active scope). The three-arm experimental runner requires the same pre-existing frozen model artifacts and dedicated offline sequential CPU process as its parent cache experiment. Set OPENBLAS_NUM_THREADS, OMP_NUM_THREADS and MKL_NUM_THREADS to one, and run python bench.py REQUEST PRIVATE_SOURCE_ROOT --repeats 6 (multiple of six). REQUEST uses the prior retained-only diagnostic schema and exact source SHA-256, no labels; actual access/scope must be independently approved. The request itself and source/media/weights/prediction rows are omitted. Historical pp_inferences remain logical evidence counts; net executed reads are counted separately. No model promotion, new data, accuracy change or qualifying 95%/100ms result.
