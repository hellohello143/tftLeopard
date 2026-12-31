# Existing exact quantile opt-in on December preview development images

No new optimization was written. Native720 default remains the frozen exact viewport router and normal candidate-box geometry. The previously implemented opt-in exact small-ROI quantile worker is bound as an alternate inner predictor to the **same existing full automatic viewport route**. The frozen opt-in source and underlying model/guard are not edited. Its existing tests cover numerical scalar parity across small ROI sizes, dtype/fallback handling and complete candidate geometry records; original three tests were rerun successfully. The rejected panel delta-buffer variant is not composed with this worker.

Four previously disclosed December context rendered previews (source hashes verified, no labels read) plus two generated geometry canvases (full and symmetric matte). Two fresh single-core CPU processes, same single-thread model session per run, 24 balanced alternating pairs per case. Exclude decode, model initialization and disk I/O. Exact canonical whole-route nested output (excluding timing keys only) matched through all **288 pairs**; no score or evidence changes measured, no distinct games gained through repeats.

| Cohort/run | Default p50 / p95 ms | Existing opt-in p50 / p95 ms |
|---|---:|---:|
| December previews run 1 | 43.015 / 74.033 | 35.502 / 77.636 |
| December previews run 2 | 41.785 / 82.244 | 37.464 / 82.730 |
| Geometry controls run 1 | 33.185 / 113.619 | 31.191 / 97.853 |
| Geometry controls run 2 | 27.416 / 43.280 | 28.581 / 48.248 |

December median reduction replicates (17.5%, 10.3%), but p95 does not improve; control tail is mixed. Keep opt-in research status, no default promotion and no speed guarantee on actual diverse gameplay. Baseline and candidate observations are correlated repeated dev images, not independent accuracy, training, representative latency or final qualification.

Run bench.py with original pinned private input manifest/raster assets and local existing model prerequisites. Generated harness tests use no private records; original opt-in tests remain in sibling package. Both measured aggregates included; no private pixels, values, per-frame outputs or source references exported.
