# Terminal/static exact alignment preflight

The standalone terminal corpus query intentionally does not join static catalog rows. A provider's dataset revision is not a gameplay patch; a raw source-reported patch/folder build is not a verified exact game-build-to-Data-Dragon mapping. This additive tool asks whether a proposed scoped terminal/static research alignment is even a **metadata-compatible candidate for separate local review**. It never joins rows, searches names/entities, infers historical game facts, resolves placeholders, or moves terminal facts into a timeline.

Python 3.9+, SQLite 3.37+, existing sibling agent-preflight/query_v2 metadata adapter. From this directory:
```sh
python align.py --root ../ --static-db ../riot-static.sqlite < /local/alignment_request.json
```
Illustrative request (not a claim that a terminal player/game belongs to this set/build):
```json
{
  "corpus":"ranked2022",
  "publisher_revision":26,
  "source_version":{"kind":"filename_build","value":"12.23"},
  "set_id":"8",
  "queue":"ranked",
  "locale":"en_US",
  "catalog_version":"12.23.1",
  "catalog_kind":"champion",
  "source_namespace":"ranked2022_unit_dictionary_key",
  "namespace_prefix":"TFT8_",
  "bridge":null
}
```

Exact terminal corpus and publisher revision: ranked2022 supports only raw filename-build evidence; set4_2021 supports only raw source-reported patch; ranked2020/set65_2022 require `source_version:{kind:"unavailable",value:null}`. The request is about possible metadata alignment, and neither a declared build label nor a proposed set/queue is checked against terminal rows. Static version is exact three-part CDN version, kind champion/trait/item/augments, locale only archived `en_US`. The static metadata check requires version-list membership, exact known endpoint for that locale/version/kind, successful response, exact provider version, valid archived response SHA, byte count and nonzero source-key row count. No substitutions, successful neighbor search or fallback to previously excluded original snapshots; missing/403 recorded data is not proof a catalog never existed. It does not recompute source bytes or inspect any entity values.

Only ranked2022 exact unit dictionary namespace + champion kind with an explicit `TFTn_` prefix, and trait dictionary namespace + trait kind with an explicit `Setn_` prefix, are curated for a possible future exact-key adapter. The prefix is explicitly declared, never derived from the set or build. Other existing historical key types (ranked2020 raw dictionary, set4/set65 array or alias, numeric item, raw augment, unknown) remain blocked. No display-name or cross-set lookup and no treatment of explicit zero-field membership as unit deployment.

## Independent bridge metadata

Even if terminal metadata and static metadata both exist, alignment is blocked without independently reviewed caller-attested bridge metadata:
- Exact same request scope: publisher revision, source-version object, set, queue, locale, catalog version/kind, source namespace/prefix.
- Exact `source_archive_sha256`, exact `snapshot_sha256`, `review_receipt_sha256`, `verified_game_build_declared` (explicit full build token, not automatically the source-reported string). The bridge must bind the independently reviewed build-to-static-snapshot mapping, not a numerical guess.
- `catalog_namespace`: `exact_source_key` or `exact_provider_id`; explicitly distinguish them.
- Five booleans must be literally true: `independent_review_declared`, `completed_game_scope_declared`, `exact_key_mapping_declared`, `set_queue_membership_review_declared`, `no_ambiguous_or_placeholder_keys_declared`. A placeholder set/queue/locale, unknown namespace, ambiguous key or missing review remains blocked. Scope membership is not encoded by the static endpoint alone.

The bridge structure is **validated only as submitted metadata**, not independently checked game/build/namespace or receipt truth. A shape-compatible result is `bridge_metadata_compatible_for_independent_local_review`, never a claim the requested rows, keys, set membership or unique game exist. The remaining next checks are included in every response. No source joins, local or external, execute from this preflight. Data rights must separately be checked; `rights_verified`, `game_build_verified`, `set_queue_membership_verified`, `temporal_alignment_available` and `join_executed` remain false. Hashes of actual archive/catalog source metadata are reported, but untrusted source locators, entity values, terminal payloads and the submitted private review receipt digest are not returned. Keep all metadata outputs local unless specifically authorized.

## Verification

The SQLite static authorizer permits only fixed version/catalog source metadata and shape checks, not entity columns. The sibling terminal metadata preflight excludes terminal payload rows. All connections are read-only; no network/API credentials or external data access. Seven generated tests pass covering exact snapshot absence/failure, no neighbor inference, locale/provider mismatch, raw version facet and namespace restrictions, digest and scope mismatch, mandatory bridge/ambiguity attestation, and no raw rows/locators. Run `python -m unittest -v test_align`.

The separate local metadata check uses five illustrative requests across four installed historical corpora. All five blocked: exact requested 9.24.1/10.24.1/12.23.1 static champion snapshots recorded unavailable, while requested 13.1.1 metadata existed but did not establish any bridge to the illustrative 12.23 filename build. These are not verified game version/namespace memberships. No raw row or actual entity match read or performed. See `LOCAL-CHECK.json`.
