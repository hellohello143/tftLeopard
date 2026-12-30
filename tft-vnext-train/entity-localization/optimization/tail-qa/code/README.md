# Entity tail QA and scoped exact-frame cache

The frozen V2 proposal optimization is unchanged; this directory adds profiling and optional dispatch. The real HUD quality-speed gate is independent: all unsupported native HUD fields are withheld, and old stills do not establish modern native qualification.

## Measured CPU budget

Fresh paired replay uses decoded RGB CPU with one thread in native threadpools. It actually invokes the full stage+scene+localizer+OCR path and entity candidate path separately and then as a serial pair. Existing 7+2 historical stills and 3 native diagnostic scenes are private and hash-checked; no source pixels or row-level identifiers are in the aggregate. Generated dense and sparse masks test proposal count stress, not accuracy.

- Historical 7: HUD median 32.5ms / p95 38.5ms, entity 41.8 / 47.9ms, serial pair 73.8 / 160.2ms.
- Fresh-exact historical 2: HUD 31.8 / 33.5ms, entity 37.7 / 43.3ms, serial pair 74.1 / 133.3ms.
- Generated dense 640×640, 289 proposals: entity 67.0 / 69.9ms.
- Three native 1920×1080 diagnostics, 119–413 proposals: entity 257.7 / 355.5ms, **no eligible HUD fields**; serial pair 318.4 / 495.2ms. This is parity/performance research only; the dispatch interface refuses native geometry.

Timing distributions include cold-excluded compute and contention on this host; no video decode, output storage, model loading, source transfer, or independent accuracy evaluation. Most observed latency spikes were also high process CPU time, so they cannot all be attributed to scheduler contention. Some integrated p95 spikes did include off-CPU delay. See PUBLIC-TAIL-PROFILE.json for all distributions, process CPU and context switch dimensions. Production pipeline budget remains unresolved, particularly native-size processing; the user-specified 100ms target is full-frame HUD-only and is not satisfied by timing an unsupported reject path.

## Persistent opt-in runner

runtime_dispatch.py loads the exact SHA-verified numeric forest bytes once, makes arrays read-only, and reuses the immutable model object. It is candidate-only and must be called after the existing rights and source/profile review gates. Unsupported 640×640 geometry is refused; it is not a native model fallback.

The bounded in-memory LRU reuses only exact identical RGB pixels, scoped to the same source, reviewed profile, grant, model and optimized implementation. Each call attaches its own original PTS; cache entries store JSON candidate payload only, not media or old timestamps. Grant checks run before and after lookup; revocation clears cache and denies output. Callers cannot mutate another result through a cached Python list. No persistent cache, playback privilege, fact promotion or cross-source deduplication.

Generated cache microbenchmark of 30 hits on three repeated exact frames: median 1.50ms (p95 2.38ms) versus uncached median 58.5ms (p95 128.7ms). This includes frame SHA and serialization roundtrip, but **not new-frame throughput**. See PUBLIC-CACHE-BENCHMARK.json.

Run the generated tests and cache exercise (no private source data):

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python tft-vnext-train/entity-localization/optimization/tail-qa/code/test_dispatch.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python tft-vnext-train/entity-localization/optimization/tail-qa/code/cache_benchmark.py --out cache-profile.json
```

profile_tail.py requires the pinned private historical stage/localizer/scene models; exact replay with --include-private additionally requires the existing approved local historical and native diagnostic stills. Do not publish private file paths, media, row predictions or derived real weights.
