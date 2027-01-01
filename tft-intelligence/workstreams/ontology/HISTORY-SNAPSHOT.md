# Optional prepared ontology history

The existing CLI and `ontology.history` remain unchanged. For a repeated
query workload on one immutable local observation release, use the optional
`HistorySnapshot` class in this directory:

    from history_snapshot import HistorySnapshot
    prepared = HistorySnapshot(rows)
    records = prepared.history(segment, pov, cutoff_ms)

The constructor copies the source records, runs the existing complete
validation, and precomputes eligible historical observations. Every dependency
must be eligible in the same segment and POV, so transitive taint is removed.
The validator already requires parent availability no later than child
availability and forbids mixing real and synthetic evidence. Consequently
cutoff-independent eligibility is safe for a validated one-scope dependency
chain: later queries simply bisect the exact availability ordering. The
default excludes synthetic observations, and all queries still exclude
unknown/conflict/out-of-scope, API/unavailable, and non-input fields. The
result is historical evidence, not a reconstructed current state or a new
model inference. Every result is copied so changes to it cannot affect later
queries. Rebuild after the source bundle or field catalog changes; the
snapshot is not a live view. This implementation trades one-time CPU and RAM
for repeated queries; it is not meant to speed up a single CLI invocation.

Generated regressions compare the original implementation at exact time
boundaries, other POVs and segments, synthetic exclusion, transitive taint,
invalid dependencies, and input/result mutation. Cutoffs must be integers
(as in the existing CLI), avoiding nonfinite values. All 19 existing
ontology tests and 3 new tests pass.

## Repeated-query experiment

Synthetic-only metadata from the original eight-row fixture, copied into
disjoint IDs, multiple source scopes and distinct offsets; shuffled before
validation. Sixty warm, interleaved paired queries after five warmups
varied segment, POV, cutoff and synthetic inclusion. Every query matched
the original record list exactly (including record order and no-result
queries). Local Python 3.12 CPU timings, in milliseconds:

| Generated rows | One-time snapshot build | Original query p50/p95 | Prepared query p50/p95 |
|---:|---:|---:|---:|
| 800 | 15.175 | 4.2076 / 5.9343 | 0.0571 / 0.3057 |
| 8,000 | 175.014 | 84.7022 / 115.8763 | 0.1905 / 0.8434 |
| 32,000 | 981.014 | 549.1347 / 650.5831 | 0.2230 / 2.0239 |

Build time excludes the already available input rows, but includes the deep
copy and validation. Timings measure Python history calls and detached
return objects, excluding disk load, process launch and JSON output.
Synthetic engineering fixture only; no matches, media or recognition
accuracy measured.
