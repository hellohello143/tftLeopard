# Typed exact static catalog query

The original Atlas `agent_catalog.py` performs full-text or exact-key lookup over several corpora; historical `text-stockpile/query_v2.py` already handles terminal row/field filtering, and its preflight/alignment/readiness tools already check metadata-only source compatibility. This small addition fills a distinct gap: **typed semantic equality filters on exact provider static reference snapshots in the existing catalog**, preserving unknown and ambiguous results instead of treating missing fields as no matches. It does not duplicate those terminal or temporal query modes.

This adapter reads only the selected `static_entity` or `riot_item` catalog records and the corresponding local source-derived reference JSONL and manifests. No source/asset downloads, terminal payloads, video, private gameplay labels, model predictions or gameplay observations are read. The host supplies trusted exact file digests for the appropriate manifest and derived rows; the tool verifies local bytes, exact version/locale/provider source metadata and the catalog payload's canonical JSON equality with the corresponding exact source-derived records. The selected catalog rows must completely agree with the pinned local derived snapshot, including the original key, scope and source path. This detects stale/incomplete catalog snapshots; it does not authenticate the original HTTP response, independently validate rights, or verify live game-build/set/queue membership.

## Example

From the `tft-intelligence` directory, with the trusted local catalog already built and file pins from an independently trusted release:

```sh
python static-semantic-query/query.py --db catalog.sqlite \
  --manifest-sha TRUSTED_MANIFEST_SHA --rows-sha TRUSTED_DERIVED_ROWS_SHA <<'JSON'
{"scope":"static_provider_reference_only","version":"16.24.1","locale":"en_US","kind":"champion","filters":{"cost":3},"mode":"coverage","offset":0,"limit":20}
JSON
```

For ordinary static definitions, use the pins for `reference/riot_static/manifest.json` and `reference/riot_static/entities.jsonl`. For `kind:"item"`, use `workstreams/items/items_manifest.json` and `workstreams/items/riot_items.jsonl`. The item manifest directly declares its derived table SHA, bytes and total rows; the separate item source metadata must support the exact version and locale. The tool never maps community classification hints or names to an observed object.

Exact three-part CDN version and archived en_US locale required. **Provider CDN 16.24.1 is a candidate coordinate, not a verified global PC Set19 patch 19.2 or post-hotfix build.** No nearest version, set/queue inference, alternate-locale substitution, temporal lookup, or terminal history is available. Wrong version reports explicit `exact_snapshot_unavailable` with unknown counts, not zero.

Kinds/fields: all include exact `provider_id`, `provider_key`, and `name` (item uses direct publisher source field-name mapping). Additional typed fields: champion `tier`, `cost` (integer); queue `queueType` (text); stage-round-data `stage`, `round` (integer), `mode` (text); unlockable `requiredPlayerLevel` (integer), `fieldInCombat`, `requiresPostCombatUnlock` (boolean). Traits, augments, encounters and items have only the common fields; class hints, arbitrary JSON paths, conditions, range, fuzzy name and guessed fields are intentionally unsupported. Equality is strict type/exact, AND across filters. No SQL text enters the request. All fields have explicit valid/missing/null/invalid bins. A known predicate mismatch rules out the definition; a missing/null/invalid predicate with no known mismatch remains unresolved. Explicit value zero or false is valid, not missing.

Default recommended `mode:"coverage"` returns aggregate counts without row-level values. Only authorized local use may request `mode:"rows_local"`, which returns a bounded deterministic page (max 200) of exact local catalog refs and permitted typed fields/statuses, never raw payload or source links. Keep local row output private; no publication right is implied. Ambiguous provider ID groups are counted, and multiple matching definitions never resolve to one entity or uniquely observed state. `one_definition` means one matching static reference, not match-instance identity. An absent field or definition cannot establish gameplay absence. An empty filter counts all exact definitions.

## Measured local audit

`benchmark.py` runs eight fixed coverage-only queries ten times with the existing authorized local static catalog and source-derived metadata. Actual response equality across repeats. Wall time includes local pin verification, source-derived parse, read-only catalog selection, exact row parity and query aggregation. It does not include source retrieval or model execution. The aggregate is `LOCAL-AGGREGATE.json`, with no individual rows.

Important signal: the candidate 16.24.1 champion snapshot has **16 exact static cost=3 definitions out of 94**. The older 14.24.1 champion snapshot yields **0 verified cost=3 matches and 159 unresolved**, not evidence there were no three-cost definitions. The newer provider item snapshot has 170 definitions; older has 340. The exact requested adjacent 16.24.2 source is unavailable, not a nearest fallback. Other cases measure trait, unlock condition field and stage-round static coverage. All measured p50s were 6–14 ms and p95s 7–14 ms on this one local filesystem/runtime; these are illustrative lookup timings, not model accuracy, video/analysis speed or general latency guarantees.

Seven generated tests pass: explicit zero vs missing/null/invalid, ambiguous provider IDs, local pagination, exact scope/version no fallback, unknown vs no-match, semantic type-safe parity, tamper/incomplete catalog refusal, and distinct item source mapping without heuristic classes. Re-run with `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_query.py`. No existing default or registry modified; no new gameplay. For terminal history and actual time/POV observations use the existing correctly scoped tools.
