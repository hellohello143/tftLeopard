# Composite observed-shop and independent static reference query pilot
A bounded typed batch planner reuses the existing exact private Atlas still evidence context and the existing exact static semantic reference adapter. No new data schema, current/temporal truth, machine recognition claims or inferred identity joins. Local explicit private flag and exact DB digest; read-only snapshot context per batch; repeated exact source/claim/reference requests deduplicate only within that batch. Private response holds evidence catalog keyed by claim ID with all source, review, contributor, candidate/reference and relation payloads intact. Requested references use explicit exact coordinates, not names or prices inferred from pixels. Missing/ambiguous/unverified capture build and canonical identity leave observed-to-reference join null even if static definitions exist. The code currently supports direct champion reference coverage (exact provider_id, name, cost fields); unsupported locale yields unknown counts and no lookup/fallback. It does not generate temporal/current-side answers.

## Typed routes
Each question has unique id and exact kind. 
* offer: source_sha256 + indexed slot (1–5); directly reviewed occupation, bounded geometry, literal name/price claims, canonical identity status. Missing absolute index is unknown, not empty; no guessing from unindexed records.
* source_completeness: exact source SHA, returns indexed/unindexed reviewed records and missing absolute indices. Visible empty versus partial unknown remains explicit.
* compare_offer_reference: same offer inputs plus independent reference {version, locale, kind:"champion", filters}. This returns a *separate* reference coverage response and null observed-reference join, never a canonical match or verified price agreement.
* reference_coverage: explicit reference only; exact supported local metadata, unknown unavailable snapshot, no fallback.
* as_of_current: refusal because this exact source domain contains still-only retrospective observations. No evidence query.
Malformed/bool index, duplicate question IDs or JSON keys, missing/extra fields, nonfinite data and unsupported filter types reject before reading. Private result writes exclusively to a new 0600 local file; no row contents printed.

## Actual diagnostic
14/14 predeclared typed questions passed on the already-reviewed Wave3 private metadata and the prior exact static reference corpus. Exact parity against existing directly queried Atlas: 3 snapshots, **78 complete evidence payloads and 78 linked contributors** equal, plus all four static-reference payloads (three actual reference queries and one unsupported locale). Across 102 claim references, 78 unique evidence reads and 24 reused; 6 static-reference uses, 3 actual calls, 2 exact duplicates reused, 1 unsupported locale not run. Dedup counts exclude independent direct-parity verification calls. Three source/index/current questions returned explicit unknown/refusal; two observed/reference joins unknown even with an exact reference snapshot. Candidate static 16.24.1 cost3 coverage =16 definitions, not a unique match or live price. Older 14.24.1 cost3 has 0 exact matches and 159 unresolved (not proof no such units); 16.24.2 missing snapshot has unknown/null counts. All 13 prior canonical shop identities remain unknown. No source media, new visual/model benchmark, current capture or timing claim.
Six generated tests cover validation before reads, unsupported locale, current refusal with absent data, explicit private flag and exclusive file mode. Private rows not packaged.
    
    python -B planner.py <typed-request.json> <approved-still.sqlite> <exact-db-sha256> <local-reference-catalog.sqlite> <new-private-output.json> --private-local
    python -B audit.py <exact-prior-private-atlas.sqlite> <exact-local-reference-catalog.sqlite> <existing-private-dir> <new-aggregate.json>
    python -B -m unittest -v test_planner.py

Only source, expected aggregate outcomes, tests and actual aggregate counters are public. Old Atlas, static query and default behavior unchanged.
