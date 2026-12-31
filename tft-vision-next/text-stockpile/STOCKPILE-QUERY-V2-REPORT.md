# Stockpile query v2 — bounded, exact terminal-reference queries

Additive offline `query_v2.py` preserves original `query.py` and all databases. It reads only completed standalone local SQLite terminal exports, `mode=ro`/query-only (immutable if checkpointed, read WAL if present), no data writes/network/resampling/training. No match timeline or decision availability; source publisher revisions are not Match-V1 API versions or verified game patches. Group ordinal remains provisional and local to one explicit corpus. Both source-provenance and raw payload outputs are for authorized local use; no source rows or locators in this release.

```sh
python query_v2.py catalogs
python query_v2.py catalogs --requires region
python query_v2.py ranked ranked2020 --revision 2 --placement 1 --complete-only --limit 5
python query_v2.py ranked ranked2022 --region kr --build 12.23 --complete-only --limit 5
python query_v2.py game set4_2021 10 --region euw --complete-only
python query_v2.py coverage set65_2022 --field units_raw --field augments_raw --complete-only --limit 1000
python query_v2.py ranked ranked2022 --entity-kind unit --entity-id TFT8_Example --limit 10
```

The build/region/ID values above illustrate exact query syntax, not verified availability of those particular values. Supply `--root` for the directory containing four decompressed exports, or `--db` for one explicit local completed standalone export of the chosen corpus. `catalogs` always describes all four supported terminal exports under root (optionally one corpus, publisher revision and capability); unavailable local exports or missing corpus metadata are explicit. It reports publisher dataset revision, archive/publisher metadata SHA, publisher declared license, source-member count and ingestion row totals; not raw URLs/file names, no assumed match completeness from source rows. No registry/network refresh. Local schema-only/catalog metadata sanity check found all four exports completed; no actual payload rows queried for this release.

## Capability matrix

| Corpus | Filterable region | Filterable version facet | Exact entity-key adapter |
|---|---|---|---|
| ranked2020 | Unavailable | Unavailable | Exact dictionary key in `units_raw` / `traits_raw` |
| ranked2022 | Raw source-filename region (case-sensitive) | Raw source-filename client build via `--build` | Exact `TFTn_...` unit / `Setn_...` trait dictionary namespace or explicit `zero_fields` member |
| set4_2021 | Publisher-declared corpus EUW only, not actual per-match region | Raw `patch_version` via `--patch` | Withheld pending array/alias mapping; no guess |
| set65_2022 | Unavailable | Unavailable | Withheld pending array/alias mapping; no guess |

`--revision` refers solely to publisher corpus revision; mismatch rejects. Unsupported region/build/patch/entity requests reject, not silently widen. Region/build in ranked2022 are exact string equality, never verified capture facts. EUW filter on Set4 is a corpus-level publisher scope, never a per-row observed region. No implicit cross-set namespace translation, case-insensitive fuzzy matching, or `payload LIKE`. Exact 2022 zero-field membership does not mean unit was deployed; a matching explicitly zero source token remains identifiable as zero in the returned raw dictionary/list payload. All filters parameterized.

## Complete-only and deterministic row access

`ranked` selects legal placement 1–8 and excludes conflicted groups even by default. `game` may expose conflicting variants for local diagnosis, never picks one silently. `--complete-only` requires exactly eight variants and eight distinct placements, min1/max8, all eight actual SQLite integer-valued placements within 1–8, no conflict. Thus fractional, null, incomplete or extra placements cannot qualify accidentally. Uses indexed per-group correlated tests rather than building a cross-corpus group view for a small ranked page. Order explicitly `group_no, placement_raw, payload_sha`; `--limit` 1–200 and `--offset` 0–50,000 for row queries. Scope remains terminal variant query, not player identity or independently proven match count. Duplicate historical payload variants retain all source origin digest references.

Every selected row's canonical stripped payload hash is checked before return; unexpected top-level fields reject. Returned local provenance includes corpus archive SHA, publisher metadata SHA, member SHA/count and missing/unbound origin status. Raw upstream source file paths, URL, record number and raw player/match IDs are never returned by this helper. Digest binding is to the locally recorded ingestion manifest/variant, not re-fetched archive verification or source authentication.

## Coverage

`coverage` receives one or more explicitly supported top-level `--field` keys. It counts **missing, explicit null, explicit numeric zero, boolean, empty list, empty object, empty string, other present** on a bounded deterministic ordered sample (default 1,000; maximum 50,000; optional offset and exact corpus filters). Legal placement/nonconflicting group required; optional complete-only. Result includes sample row count, limit/offset, archive SHA; no raw payload values or individual row output. Sample counts are not full-corpus coverage or a count of independent matches. For 2022, exact zero-valued entity fields are deliberately stored in the `zero_fields` list by importer; absence of a dictionary key alone does not mean zero.

## Validation

Eight generated fixture tests passed, covering all four standalone export descriptors, strict revision/region/build/patch capability checks, deterministic complete-only / incomplete / fractional and conflicting group behavior, coverage presence categories, exact namespace filtering, source archive/member digest-only provenance, tampered payload SHA rejection and actual CLI read-only bounded query. Local metadata-only sanity check observed four existing completed exports; actual data rows queried: 0. No raw payload/source rows, private media, live player tracking, source permission changes or model results in source release.
