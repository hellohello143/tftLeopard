# Terminal Match-V1 source receipts and explicit metadata

Additive local-only receipt/metadata options on the existing `import-match` command, plus stricter version/presence checks. No networking, API credentials, source acquisition, PUUID or player-name export. The immutable Atlas schema is unchanged; metadata uses existing retrospective facts and evidence/source rows. Old receipts are not required by default. Synthetic tests only, no actual match payload imported or evaluated in this release.

## Example

For a permitted **local** Match-V1 response, create a caller-attested sealed receipt using an explicitly supplied regional routing group. This is not an API login, provider-issued signature, or authentication of source truth. The receipt seal detects changed canonical fields; the exact receipt file and original payload hashes are also verified at import. Use `--rights own|permission|licensed` only when actually authorized for this terminal analysis. `--region americas|asia|europe|sea` is an explicit recorded regional routing label, never inferred from a match ID. Optional UTC retrieval time is a caller assertion, not a game capture timestamp. No training or redistribution permission inferred.

```sh
python match_import.py --input permitted-local-match.json --region americas \
  --rights permission --retrieved-at-utc 2026-12-30T14:00:00Z \
  --out local-match-receipt.json
python tftdb.py import-match permitted-local-match.json \
  --rights permission --rights-note 'Private terminal analysis authorized' \
  --receipt local-match-receipt.json --require-receipts --terminal-metadata \
  --out terminal.json
python tftdb.py build terminal.json terminal.sqlite
python tftdb.py verify terminal.sqlite
python tftdb.py export terminal.sqlite facts
```

`--receipt` repeatable, each receipt must correspond to exactly one supplied payload hash. Mismatched rights/provider/region/scope/seal, unexpected fields, duplicates, or orphans reject. `--require-receipts` requires all supplied payloads to have receipts. Old import without flags remains accepted for valid records, no receipt facts manufactured. Receipt recorded as separate metadata-only manual source and `annotated` retrospective facts, distinct from raw API facts; exact source digest and pointer to receipt fields preserved. The receipt carries `provider_authentication_verified: false`, `training_permission_inferred: false`, `redistribution_permission_inferred: false`; caller may not mutate these assertions to true. Receipt metadata does not independently grant access rights. Raw API docs and receipt inputs stay local. Match identifier hashes remain linkable to someone with matching originals; not anonymization against an informed observer.

`--terminal-metadata` adds raw source version, set core name, set number, queue ID, and API-reported `game_datetime` Unix epoch millis (validated 2000–2100; reject seconds, noninteger, invalid values); duration terminal seconds and absent/null states explicit. `game_datetime` is wall-clock terminal API metadata only; never used to make a round, source frame timestamp, POV availability, or game-time alignment. No event or causal inference. Presence notes distinguish missing parent pointer (`presence=missing`), explicit source null (`presence=explicit_null`), and present values (`presence=present`). Explicit numeric zero stays `known` zero and an empty list stays count zero or exact empty list, not missing. Version 1 continues conservative participant import; no inferred arrays or items when historical version restricted. Empty/unknown/nonpositive/noncanonical `data_version` rejects; positive canonical integer token kept as normalized raw text. Tested v2 enables explicit rich terminal fields; documented v1 stays conservative; any other numeric version is preserved but quarantined (no interpreted player values, unit/item/trait/augment fields, or shared patch group). `match.api_data_version_support` is an annotated local policy field, not a provider assertion. Metadata validation is fail-closed even when optional output facts are not requested. Each input is decoded and hashed from one bounded exact-byte read (64 MiB payload, 64 KiB receipt), with duplicate JSON keys and nonfinite values rejected.

Patch identity includes exact data version and raw set/core/queue presence/value, plausible reported game-version format and explicit receipt provider/region when supplied; incomplete set/queue scope, unknown numeric schema, and invalid/placeholder/unrecognized game-version formats are isolated to that match. `match.game_version_validity` is an annotated local format status only; a valid-looking dotted version is still unverified. Optional `match.game_version_raw` retains a nonempty safe raw placeholder string separately, while patch display says unknown and no similar-match sharing occurs. No automatic numeric/string, legacy/current set/queue, or cross-version alias join. `patches` display fields remain compatible with earlier consumers; use patch ID plus raw metadata facts for scope-sensitive queries. This is not a claim that different matches with identical explicit facets share a capture build or independent split.

### Tiny generated agent query example

From terminal SQLite, retrospective fields are directly queryable using existing `tftdb.py export` (no raw match/participant IDs). For example, select returned JSONL rows where `field` is one of `match.game_datetime_unix_ms`, `match.receipt_provider`, `match.receipt_routing_region`, and `economy.final_gold`. In the generated fixture, a source-reported zero is represented as `{"field":"economy.final_gold","status":"known","value":0,"note":"presence=present","access":"retrospective","start_ms":null}` (excerpt only; actual table includes IDs/evidence links). A missing level field has status `unknown`, value null and explicit missing note. Receipt provider facts are `mode:"annotated"` and use a separate metadata-only source, never mistaken for authenticated API claims.

## Verification

Ten generated new tests passed: receipt→CLI import→sealed Atlas SQLite validation; optional explicit wall-clock metadata and no raw identifiers/timeline; omitted/null/zero/empty distinction; invalid/unknown data version; malformed date/queue; exact patch identity separation across versions/set facets/incomplete metadata; receipt region partition plus backwards optional invocation; receipt tamper/extra fields/rights mismatch/orphan/duplicate/required-absence controls; high unknown numeric schema quarantine and placeholder game-version patch isolation. Existing 47 Atlas schema/agent regression tests passed. No real match/terminal record, source receipt, credential, user identifier or raw source media included. No network calls, no new dataset or model accuracy claims.
