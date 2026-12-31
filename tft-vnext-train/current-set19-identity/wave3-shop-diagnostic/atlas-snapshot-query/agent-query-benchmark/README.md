# Deterministic agent-query benchmark on actual reviewed metadata
Nineteen questions, fixed expected typed values and three repetitions before querying. The existing Atlas still SQLite query adapter reads private reviewed metadata only, and the existing additive 17-record benchmark registry reads allowlisted public aggregates only. No source-media reads, no new predictions, external services, free-form model-derived truths, qualification or schema replacement. Metadata database SHA, exact query adapter, predeclared expectations, registry source/pin manifest are checked; registry revalidates all of its linked aggregate pins. Database subject/evidence integrity checked on read.

Questions cover two complete source-local indexed shops and a separate cropped unindexed review, visible empty versus unknown and absent absolute position; manually visible raw literal fields versus withheld canonical identities; all 78 evidence contributors (66 direct visual ROI links, 12 review notes) tied to same exact source; missing source rejection, same-hash/different-family duplicate rejection, unknown date/patch/still-only context; public registry separation of generated, real rendered development, historical, retained diagnostic and qualification; assisted vs frame recognition and rejected geometry transfer; unknown result/empty qualification queries; private access flag. Expected JSON contains counts/statuses, not literals or coordinates. Actual frozen response equality uses canonical JSON (boolean false cannot pass as integer zero). 19/19 unique questions, 57/57 repetitions passed. No known machine facts or current-live qualification. These are deterministic query semantics/integrity checks, not ML accuracy or independent gameplay test answers. Duplicate-case test mutates an in-memory copy only (no database writes).

## CPU query timings
| Endpoint scope | Calls | p50 (ms) | p95 nearest-rank (ms) |
|---|---:|---:|---:|
| Exact Atlas source snapshot | 27 | 18.167 | 42.523 |
| Multi-snapshot + counters | 3 | 32.414 | 34.159 |
| Full 78-claim evidence batch | 3 | 508.311 | 721.946 |
| Explicit unanswerable checks | 6 | 16.150 | 20.276 |
| Source context query | 3 | 10.429 | 10.801 |
| Full public registry query | 12 | 5.979 | 15.615 |
| Scope guard | 3 | 1.161 | 3.535 |

CPU time includes exact read/parse/metadata and schema integrity validation plus query extraction, excludes setup/imports, source images, constructing database and output write. Tiny repeated fixed workload, no general latency/throughput promise. Full evidence batch includes repeated existing validation; a future optimized batch API could share one validated immutable read, but no caching or replacement in this experiment. Mixed-scope overall timing is descriptive only; do not compare evidence batch and single-field query as equivalent. 

Run with the exact previously generated private SQLite path, existing project modules and pinned public aggregates: 
    python -B bench.py <approved-private-atlas.sqlite> <new-aggregate.json>
Four tests check frozen question/pass relation, omitted-index vs unknown handling, percentile definition and typed boolean distinction. The private DB/snapshots, source rows and literals are excluded; only aggregate counts and source-safe checker are published. Project defaults unchanged.
