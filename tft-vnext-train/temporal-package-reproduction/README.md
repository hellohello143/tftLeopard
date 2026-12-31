# Read-only reproducibility check for a selected native evidence package

This is not another artifact discovery report or Atlas field-availability view. The existing occurrence artifact index verifies listed artifact envelopes, source/native raster pins, and where reports can be linked. The existing Atlas validator checks referential and epistemic schema constraints; the cross-layer HUD audit checks one exact native field/ROI comparison. This additive **package-integrity check** re-runs the already existing index from its exact original inputs, verifies one frozen Atlas still release against the complete explicit PNG-source roster, recomputes exact raw RGB crop hashes, and checks recorded cross-layer HUD artifact pointers against that exact release. It does not repeat detection/recognition or create new labels. No reviewed observations from actual games are shipped.

## Exact local inputs

Python 3.12, Pillow and existing native/body-intake/Atlas dependencies. Keep all artifacts private; authorized retrospective local analysis only.

1. Original completed native single/shard receipt, current active grant registry, original body-intake directory/link receipt, original private artifact manifest.
2. Frozen output of the existing `../temporal-artifact-index/artifact_index.py` from those exact inputs, pinned by its original byte hash.
3. One explicitly selected valid Atlas still JSON release containing **only still sources belonging to this native selected export** (catalog/manual metadata sources can remain separate; other still releases must be explicitly excluded upstream, not filtered inside this verifier).
4. Package plan, exact byte hash, with all prior commitments and complete one-row-per-distinct-PNG mapping:
```json
{
  "schema":"tftleopard-temporal-package-reproducibility-plan/1",
  "scope":"private_read_only_reproduction_check",
  "source_export_sha256":"EXACT_ORIGINAL_NATIVE_RECEIPT_SHA",
  "intake_link_sha256":"EXACT_ORIGINAL_BODY_LINK_SHA",
  "artifact_manifest_sha256":"EXACT_ORIGINAL_MANIFEST_SHA",
  "artifact_index_sha256":"EXACT_FROZEN_INDEX_SHA",
  "atlas_release_sha256":"EXACT_ATLAS_STILL_RELEASE_SHA",
  "native_png_bindings":[
    {"png_sha256":"EXACT_PNG_SHA","atlas_still_id":"EXISTING_ATLAS_STILL_ID",
     "occurrence_frame_ids":["f00000000","f00000003"]},
    {"png_sha256":"OTHER_EXACT_PNG_SHA","atlas_still_id":null,
     "occurrence_frame_ids":["f00000001"]}
  ]
}
```
Invented example only. Include **every** distinct PNG from the selected artifact-index occurrences, with the complete exact ordered frame-ID list (including repeated raster occurrences), and either the actual source-local Atlas still ID or explicit null if no corresponding Atlas still exists. Null says "no Atlas still row in the supplied release"; not absent gameplay data or an empty frame. Every still in the release must be bound exactly once. One raster repeated at different native PTS is one source-local still, never multiple invented human observations. The binding is a source provenance relationship, not a time assignment to still claims.

```sh
python -m unittest -v test_reproduce.py
python reproduce.py --receipt PRIVATE_EXPORT/receipt.json --receipt-sha EXACT_EXPORT_SHA \
  --registry PRIVATE_GRANTS.sqlite --grant-id ACTIVE_GRANT \
  --intake-dir PRIVATE_BODY_INTAKE --intake-link-sha EXACT_BODY_LINK_SHA \
  --private-root PRIVATE_REPORT_ROOT --artifact-manifest PRIVATE_ARTIFACT_MANIFEST.json \
  --artifact-manifest-sha EXACT_ARTIFACT_MANIFEST_SHA \
  --frozen-index PRIVATE_DISCOVERY_INDEX.json --frozen-index-sha EXACT_FROZEN_INDEX_SHA \
  --atlas-release PRIVATE_ATLAS_STILLS.json --atlas-release-sha EXACT_ATLAS_SHA \
  --plan PRIVATE_PACKAGE_PLAN.json --plan-sha EXACT_PLAN_SHA > PRIVATE_REPRODUCTION_REPORT.json
```
Generated original fixtures only require `--include-fixtures`. Real use must have an active matching authorized local-analysis grant and private Atlas scope. The original occurrence index implementation runs in an isolated subprocess (Atlas and body-contract code have separate `contract.py` modules). Recomputes and compares full canonical JSON semantics of index bytes; hash of saved index still must match exact original pin. All source files remain read-only; temporary subprocess buffers are private; 180 s limit, bounded JSON reads. No invented dependencies or modified report contents can be hidden merely by repinning a substituted frozen index.

## What integrity is checked

- The recomputed existing index validates original native source/PTS/PPM/PNG/authority bindings, exact existing artifact byte pins and attachment scope. It must exactly reproduce the frozen index's JSON content, not just counts. The original native source need not be re-decoded again: the established completed export and original checks are reused, with their documented scope limits. This does not replay downstream models or independently substantiate their reported results.
- Atlas still schema validated with pinned original validator. Match actual source SHA to exact selected native-intake PNG, decode native RGB and verify its hash against each selected occurrence; preserve all repeated raster occurrence IDs, but don't attach them to individual Atlas claims. No implicit conversion of source-local image references to timed observations.
- Every evidence record using supported `raw_rgb` hash basis has its half-open native crop bytes recomputed against the source. A mismatch fails the package check. Other hash bases (`generated_signal`, `recorded_unspecified`, `dimension_prefixed_rgb`) are reported **not recomputed** because this adapter has no verified canonical raw-pixel formula for them; uncommitted evidence is explicitly counted. This includes counts of visible-pixel evidence without verified raw crop, and claim links with/without verified direct visible-pixel evidence. They are provenance/integrity counts, not model coverage, field availability, confidence or truth. Metadata sources without corresponding still are reported separately; their raw contents are not reverified.
- Every listed HUD cross-layer artifact must reference this exact Atlas release SHA and original native occurrence; each referenced claim/evidence link must exist in the Atlas release and match field, actual source PNG, verified ROI digest, recorded origin/status and exact value. Values are read only for consistency, never disclosed in this aggregate. Other downstream artifact types may be source-local, export-wide or detached; the existing index validates those scope relationships, not this release's claim IDs. A terminal roster report remains detached.
- Output records exact package commitments and aggregate verification/unsupported counts only. No raw values, claim IDs, source locators, new facts, overwritten labels, actual review identity authentication, additional source rights, viewer clocks, timelines or inferred publication/training rights. Authenticity of the original receipts and quality/independence of human reviews remain external prerequisites.

Bounds: 64 MiB individual JSON/PNG read; 512 MiB total verified Atlas encoded PNG bytes, 2 GiB total decoded RGB bytes; existing artifact index bounds still apply. Reject unsupported/oversize package instead of truncating. No actual raw media/labels retained or published by the verifier.

## Verification

Five generated integration tests passed on a genuine original nonzero-start VFR FFV1 RGB video with repeated pixels and a distinct absent-Atlas-row PNG. Tests use actual original native export and existing body-intake bridge, frozen index with synthetic report envelope, actual Atlas builder/schema, exact raw RGB crop hashing and index subprocess reconstruction. Recompute equal index; preserve duplicate occurrence roster; separate unsupported generated-signal crop evidence; fail missing PNG/occurrence, wrong Atlas source ROI hash even repinned, HUD report misquoted value or different release, and repinned forged index output. No actual gameplay or real benchmark data used.

Pinned public dependencies:
- `../temporal-artifact-index/artifact_index.py` SHA-256 `b692e4226899a4d8f0d38bd63c5227fc1ad3430c21da6cd2aaf5a9ff650d60b0`.
- `../still-evidence-atlas/still_contract.py` SHA-256 `55d80df3cc8dbc58a92c7e89eb80cc3e1ec0692c9ef18461f80351b18310870c`.
- `tft-intelligence/workstreams/schema/contract.py` SHA-256 `03f35d844ce441014ee0be4a590326e754bffb2e045f9c367ceb90938c1b5b62`; `checks.py` SHA-256 `7eb4ea5468a84ee86e1959f1462280ee118eaa2b114b2b725e66aa753d2816e7`.

Source, documentation and generated tests only; do not bundle private source records or diagnostic artifacts.
