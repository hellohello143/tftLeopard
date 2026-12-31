# Opt-in private exact archived recipe index

The existing file-parsing `item_events.reverse_recipes` stays unchanged. A
separate private in-memory index now reuses the pinned exhaustive graph audit
and its verified all-1,896-key parity prerequisite. It validates the actual
local archive hashes, derived table manifest and counts, source namespace,
mutator membership and component graph. Malformed/dangling/multiple recipe
rows, cycles or any Set 19 listing change fail closed rather than allowing a
new graph silently. Only explicit external archived CommunityDragon
`16.24`, `en_US` is supported; the publisher's separate 16.24.1 snapshot and
live Set 19 recipe relationships remain unknown.

In an approved private local installation, run `python -B index.py` and send
one JSON object per line. The process builds the index once. Example structure
(schematic placeholders, not actual source keys):

```json
{"scope":"external_static_recipe_candidate","provider":"CommunityDragon","version":"16.24","locale":"en_US","mutator":"EXACT_ARCHIVED_MUTATOR","component_refs":["cd:16.24/EXACT_A","cd:16.24/EXACT_B"]}
```

The two references are a multiset: order does not matter and identical
components must be supplied twice. Exact mutator and source references are
required. Unknown namespace, missing IDs, unlisted Set 19, wrong locale/version,
and malformed requests explicitly withhold all candidates. A valid query
without an archived match returns `no_archived_candidate`, not proof of
noncraftability. A match returns one limited private candidate record with
source, mutator, output reference and input multiset; no display names or
mechanics. `verified_live_recipe` is always false; publisher recipe link
always null. The index stores immutable tuples and fresh output projections.

Actual benchmark (one local runtime): all **1,896** exact archived positive
queries agreed with the existing implementation, no mismatches. Five cold
builds including pin validation and graph audit: median **88.087 ms**, p95
106.281 ms (small sample). A separate Python tracemalloc build retained about
1.15 MB and peaked at about 9.28 MB of traced Python allocations (not RSS).
A deterministic repeated artificial request schedule with 2,000 archived
positive and 500 unlisted-mutator requests had median **0.0030 ms** and p95
0.0043 ms for the typed in-process lookup and returned projection. This does
not include serialization, process startup, agent/network overhead or capture
and is not an end-to-end model benchmark.

Run `python -B benchmark.py` to rerun the real exact parity and timings, and
`python -B -m unittest -v` for seven tests (actual index, exact scope and
refusal, multiplicity, mutable output isolation, and two-request live local
process). No raw archived rows, names or media are included in this
source-only package; local source prerequisites remain private.
