# Rejected exact panel delta scratch-buffer experiment

This isolated CPU engineering variant is **not a recommended/default predictor**. It uses the existing native720 exact automatic viewport and stage-track route, unchanged model, crop coordinates, geometry scores, logical evidence, thresholds and abstention policy. The sole change replaces two per-axis concatenation/difference/absolute temporaries in the local 640×73 shop geometry band with one allocated float32 RGB work buffer reused within each panel call. Adjacent subtraction, absolute value and exact max-of-channel feature order stay the same. It is not a cache and does not share evidence between views or frames. Pinned source arithmetic is transformed only in isolated function bindings; no deployed source edits.

Profile of the four previously disclosed December-context rendered preview frames, 12 baseline calls, single core: candidate geometry 216.452 ms inclusive, quantile operations 166.942 ms inclusive (overlap with geometry), compact PP reader 106.169 ms incl. 24 ORT calls, panel geometry 68.185 ms inclusive. Independent process: candidate 240.995 ms, quantile 183.504 ms, PP reader 142.091 ms, panel 101.125 ms. These overlapping profile durations are not additive. The largest recurring stage is candidate geometry, not simply OCR. Earlier exact small-ROI quantile, width batching, local reader cache and viewport band work are separate existing experiments; do not duplicate them.

## Exact parity and timing

Generated tests verify all adjacent 8-bit pairs, transposed/reversed/one-pixel layouts, raw derivative bytes, complete original panel records on flat, random and non-RGB images at 640/1280, and unsupported sizes. The warm benchmark uses four prior-development preview images and two exact generated geometry control canvases, one with symmetric matte. Two fresh processes, single pinned CPU core, same one-thread session and alternating order, 16 pairs per case per run. No truth labels read. Complete canonical nested prediction JSON (except recursive elapsed/phase timings) matched for all **192 pairs** across both runs. Pair counts are repeats, not unique sources.

| Cohort/run | Baseline p50 / p95 ms | Candidate p50 / p95 ms |
|---|---:|---:|
| December previews, first | 38.755 / 54.800 | 36.251 / 49.566 |
| December previews, replication | 45.872 / 89.203 | 44.732 / 95.371 |
| Generated controls, first | 32.171 / 61.080 | 31.362 / 54.982 |
| Generated controls, replication | 28.871 / 60.228 | 31.204 / 59.558 |

The first result did not replicate in the p95 tail, and isolated panel microbench results also show tail regressions. With the same model, the December median reduction was small and replication p95 worsened. Reject as unsupported speed change; keep original worker, no claimed resource improvement. No cold timing, representative live-game cache hit rate or full video latency inferred: this change creates no cache at all and timing excludes model/session setup and source decoding. Source-specific geometry profiles continue to require independent real review.

Run generated tests with python -B -m unittest -q. bench.py reproduces using original private approved images and exact pinned input manifest, already installed local model and runtime; input-manifest digest check was tightened after the two measured runs, no benchmark arithmetic changed. Both run aggregates retained. No source URLs, images, per-frame values or weights in allowlist.
