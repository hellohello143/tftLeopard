# Archived recipe graph integrity and exhaustive query comparison

This is a research audit of existing `workstreams/items/item_events.py`'s exact
ingredient multiset and mutator query, not a duplicate production query API.
The audit checks pinned local source-derived tables and existing lookup code.
Only external **CommunityDragon 16.24 en_US** is audited. The archived source
has no Set 19 mutator listing: recipe presence, identical provider IDs, and
compatible listing are not verified live recipe mechanics, patch/region
availability or evidence that a player crafted an item.

Actual graph census: 1,917 definitions, 199 unique output recipes, 22 distinct
components, 398 input occurrences (20 recipes use two identical input IDs);
no components are also recipe outputs. Global and each of 35 mutator-specific
graphs are acyclic; max dependency edge depth is one. No dangling or
cross-namespace references, malformed recipe rows, duplicate output IDs,
mutator membership or count mismatches. All 199 records have the same
nonempty source-derived evidence descriptor, not 199 independently validated
mechanic observations. No external Set 19 listing.

The audit enumerates all **1,896 exact (mutator, ingredient multiset) keys**.
None has multiple output candidates, and the unchanged existing file-based
query agrees exactly on all 1,896. Wrong namespace, one ingredient only, and
unlisted Set 19 return zero archive rows; that is not evidence that a recipe
does not exist in live play. No raw IDs, names, ingredients or per-query rows
are exported.

In the included illustrative local run, full existing file parse+scan median
2.747 ms and p95 4.218 ms; a prebuilt in-memory comparator median 0.0046 ms and
p95 0.0065 ms. Audit/index construction took approximately 31.8 ms. These
measure different execution scopes (disk+parse+scan versus an already-built
lookup), not an interchangeable end-to-end speedup or model latency. The
exhaustive comparisons motivate caching if this reference is queried heavily;
no defaults or source tables were modified.

Run from this package with the pinned private local archive:
```sh
python -B audit.py
python -B -m unittest -v
```
Six tests pass, covering actual pinned graph, generated cycles/depth,
identical-component multiplicity/multioutput ambiguity, dangling/wrong
namespace, evidence/listing inconsistency and duplicate-ref refusal.
