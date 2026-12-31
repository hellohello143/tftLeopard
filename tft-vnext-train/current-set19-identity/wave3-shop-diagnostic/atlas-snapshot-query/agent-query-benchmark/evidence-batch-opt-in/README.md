# Opt-in immutable evidence context
The existing still evidence lookup validates the full release and scans relationships on each claim. This opt-in context builds a per-read exact key index after the existing read-only scope, SQLite integrity, canonical digest and schema validation. It checks an expected standalone SQLite file digest before and after reading and rejects WAL/SHM/journal sidecars. Nothing is cached across calls, releases, sources or scopes; each new context is a new explicit verified read. Closing drops indexes; defensive result copies avoid caller mutation. Time-of-use semantics are exact immutable read snapshots, not a promise to track later file changes. No raw data or model inference is involved.

The complete existing evidence output shape is preserved: claim, subject, still, source, linked evidence in original order, candidate order, referee catalog/patch, run and relations. Missing claim or source rejects; duplicate source/cross-scope, private access and altered canonical release fail closed. Five generated tests use generated metadata, no source media. Exact actual parity already verified on 3 private source snapshots and all 78 full dictionary payloads and contributor links; copy mutation and closed-context rejection verified. Existing Atlas default lookup implementation remains unchanged. No known machine facts or current-live qualification inferred.

Benchmark plan: rerun the same 19 predeclared typed questions three times per arm, only replacing the full 78-claim batch question. The other 18 are exact shared controls. Profile invocation counts only, excluding profiled calls from performance. Time query-only full CPU, cold context separate, and warm in-context same 78-payload comparison without source media; tail descriptive for n=3. Exact full payload equality precedes any timed measurements.

    python -B compare.py <approved-private-atlas.sqlite> --parity-only
    python -B compare.py <approved-private-atlas.sqlite> <new-aggregate.json>
    python -B -m unittest -v test_context.py

Actual private release/database and local literal rows remain private. This packet contains only checker, contract tests, plan and aggregate validation/timing; no query values tied to individual clips or slots.

## Measured exact-match batch
Nineteen typed deterministic questions × 3 repetitions passed per arm (57/57 each). The exact 3 source snapshots and all 78 full claim dictionaries and contributor links matched in canonical JSON. Warm full-payload parity passes after every timed batch. Profiling invocation counts: old 82 full contract validations / 78 evidence calls, opt-in 5 full validations / 78 indexed lookups. One existing read_db invocation per full batch in both routes. No profiled run latency used.

| Matched scope | Old CPU p50 / p95 ms | Opt-in CPU p50 / p95 ms | Old wall p50 / p95 ms | Opt-in wall p50 / p95 ms |
| --- | --- | --- | --- | --- |
| Full 78-evidence agent query | 424.13 / 506.58 | 31.20 / 37.18 | 424.19 / 507.95 | 31.20 / 37.18 |
| Already-read 78 full payload lookups | 311.17 / 326.32 | 5.27 / 5.81 | 312.11 / 326.32 | 5.27 / 5.81 |

Full matched question median CPU ratio 13.59×, not model recognition speed. Warm in-read batch excludes context creation and source/query ID discovery; no persistent cache. Cold separate-scope measurements: existing validated DB read CPU 7.59 / 7.77 ms (wall 7.60 / 7.77), opt-in context creation including extra file hash + index CPU 12.07 / 14.67 ms (wall 12.08 / 14.67). These two cold setup procedures differ and are not a standalone speed comparison. Each latency sample count is 3, making nearest-rank p95 the observed max, not a population tail estimate. Alternating arm order, CPU/wall measured within same private release, no concurrent benchmark assumption, no end-to-end game or prediction throughput claim. The default/production path stays unchanged.
