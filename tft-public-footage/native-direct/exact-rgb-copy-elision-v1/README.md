# Exact redundant RGB-copy elision: research only

Conversion instrumentation showed 12 same-mode full-raster copies in the panel function (9.562 ms aggregate) and 12 more in the base exact predictor (6.717 ms) over 12 warmed December preview calls. Each other crop conversion category cost under 0.7 ms aggregate. The single proposed change avoids those redundant same-mode copies only for exact plain RGB Pillow Image objects used read-only in the existing two call sites. For non-RGB and subclasses, original conversions remain. All source bytes, panel features, masks, geometry, candidate ordering, OCR crops, guards and evidence remain unchanged; no approximate cache or duplicate evidence elimination. Existing source code is transformed in isolated function bindings and the default is untouched.

Two generated tests confirm fallback conversion semantics and complete panel record/source-byte parity. The fixed PLAN was written before timing; no favorable-run selection. Two sequential fresh processes after the units timer ended, one pinned core, shared existing reader/session, four previously disclosed December previews and three generated full/matte/non-RGB controls. Eight A/A balanced noise pairs and sixteen A/B balanced pairs per case and process; exact complete nested non-timing output against warmed baseline every call. All 224 A/B pairs exact and source input bytes unchanged. A/A matches also verified. No labels read, media acquired or accuracy measured. Wall times exclude loading/decoding.

| Cohort/run | Baseline wall p50/p95 ms | Copy-elision wall p50/p95 ms | Process CPU totals ms |
|---|---:|---:|---:|
| December run 1 | 41.882 / 71.067 | 39.838 / 64.225 | 2935.436 → 2700.382 |
| December run 2 | 40.985 / 78.105 | 38.762 / 72.644 | 2881.787 → 2734.212 |
| Controls run 1 | 30.490 / 62.539 | 23.711 / 52.596 | 1645.373 → 1424.755 |
| Controls run 2 | 21.610 / 54.431 | 16.629 / 39.639 | 1297.084 → 1055.865 |

The total CPU observations are lower, but A/A noise is not negligible: December A/A CPU arm totals differ by 2.7% and 10.2%, A/A p95 block ratios span .727–1.132. In the second December A/B run, three of four p95 block ratios exceeded 1 despite lower aggregate p95. Cgroup cpu.stat was inaccessible; shared host load may remain even with one-core affinity. Thus **no robust speed/CPU-cost claim or promotion**. Keep original default; possible exact opt-in research only, stop micro-optimization work and prioritize independently reviewed live/current gameplay coverage. No source-native or qualifying current-game latency or accuracy claim.

Run original generated python -B -m unittest -q, and bench.py with approved pinned private inputs and existing local dependencies for the fixed parity/timing protocol. Both aggregate outputs retained. No private pixels, labels, per-source rows or model weights in allowlist.
