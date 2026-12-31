# Private reviewed-artifact discovery index for selected exact native occurrences

The Atlas field-availability tool already counts stored field assertions for an exact schema run/patch/class/split. The native frame bridge and body-intake link receipt already preserve exact source-local occurrences, rational PTS/time base, and native RGB bytes. This additive **read-only artifact index** fills a different gap: given that completed selected export and an explicit private list of existing diagnostic reports, discover **which named artifact types are available at each saved occurrence, which were not listed, and which reports explicitly flagged recorded discrepancies**. It links to frozen local artifacts instead of ingesting claims or adding clocks to still-only evidence. It is not a source crawler, full-video evidence coverage metric, new field requirements manifest, agent episode/evaluation dataset, reconstructed game state or synthetic action timeline.

## Exact inputs

Python 3.12, Pillow, and the existing native acquisition/body-intake dependencies. From this directory:

```sh
python -m unittest -v test_artifact_index.py
python artifact_index.py --receipt PRIVATE_EXPORT/receipt.json --receipt-sha EXACT_EXPORT_SHA \
  --registry PRIVATE_GRANTS.sqlite --grant-id ACTIVE_GRANT \
  --intake-dir PRIVATE_BODY_INTAKE --intake-link-sha EXACT_INTAKE_LINK_RECEIPT_SHA \
  --private-root PRIVATE_REPORT_DIRECTORY --manifest PRIVATE_ARTIFACT_MANIFEST.json \
  --manifest-sha EXACT_MANIFEST_SHA > PRIVATE_DISCOVERY_INDEX.json
```

Use `--include-fixtures` only for original generated fixture data. Original single or batched native export and its exact body-intake directory are required. Verify active local-analysis grant and exact SHA commitments: original completed receipt, its exact preserved copy, exact body-intake link receipt and intake manifest, all selected native occurrence locators/PTS, actual canonical PPM bytes, exact encoded PNG bytes, native decoded RGB equality, and matching diagnostic-only unreviewed original intake/source IDs. Repeated identical native pixels at different PTS stay separate occurrences even if intake deduplicates the PNG; no fake distinct images. No training/evaluation/publication permission inferred; grant rechecked after indexing.

The explicit private artifact manifest is not a search of directories. Example (all digest placeholders illustrative):
```json
{
  "schema":"tftleopard-reviewed-artifact-index-input/1",
  "scope":"private_retrospective_artifact_discovery_only",
  "source_export_sha256":"EXACT_EXPORT_SHA",
  "intake_link_sha256":"EXACT_BODY_LINK_SHA",
  "expected_occurrence_artifact_kinds":["partial_region_body","visible_contact","hud_cross_layer","timed_contact_pair","stage_loss"],
  "artifacts":[
    {"kind":"visible_contact","file":"contact-report.json","sha256":"REPORT_SHA",
     "still_occurrence_link":{"file":"reviewed-occurrence-link.json","sha256":"LINK_SHA"}},
    {"kind":"hud_cross_layer","file":"native-hud-audit.json","sha256":"REPORT_SHA",
     "still_occurrence_link":null}
  ]
}
```

All report/sidecar files are relative paths within the specified private report root. No unbounded glob or arbitrary command execution, no automatic file modification. Reject duplicates by artifact byte digest, invalid/unknown artifact kind, mismatched recorded scope, bad artifact/receipt/locator hashes, or attempted manual attachment of a natively timed/export-wide/terminal report. Bound: original intake bridge limits, maximum 10,000 listed reports and a 512 MiB reported-file read budget, plus bounded individual reads; reject rather than truncate.

### Supported artifact types and attachments

- `partial_region_body`, `stage_loss`, `visible_contact`: actual frozen outputs of the regional detection audit, stage-loss audit, or independent contact adapter. Artifact's PNG source SHA and (for contacts) native RGB hash must agree with the exact intake occurrence. These reports intrinsically remain **still/source-local** and have no times. Linking requires a separate independently reviewed exact occurrence binding, not pixel similarity, nearest-time association, source family or filename. For a PNG repeated among selected occurrences, retain the report pointer as detached source-local (even if a link was attested) rather than assigning a repeated raster arbitrary occurrence time. A unique saved image hash also does not replace the source occurrence review (other unselected occurrences may share it).
- `hud_cross_layer`: frozen cross-layer HUD consistency report with exact native locator and export commitment. Validate recorded comparison-count consistency against its rows; index no values or claim IDs, just flags indicating reports of independent discrepancy or shared review lineage.
- `timed_contact_pair`: exact two native locators and both PNG commitments, same export asset/grant. Index on both occurrences, preserving candidate/withheld status. This is a pointer to a two-endpoint diagnostic only; no movement/action/interval reconstructed.
- `sparse_track_audit`: export-wide retrospective aggregate, exact export, selected count and grant binding. **Not mapped to individual occurrences**; flag recorded known-instance disagreement or track-reuse violation where present, separately.
- `terminal_roster`: detached terminal-only comparison report. Not bound to a native asset or PTS, not proof of same match, not attached to any occurrence. Listed only for discovery in a private package. A reported roster compatibility deficit is not a temporal contradiction.

Still-only occurrence link file:
```json
{
  "schema":"tftleopard-reviewed-artifact-occurrence-link/1",
  "scope":"reviewed_still_occurrence_link_only_no_clock_injection",
  "source_export_sha256":"EXACT_EXPORT_SHA",
  "artifact_sha256":"EXACT_STILL_REPORT_SHA",
  "native_locator":{"frame_id":"f00000000","source_sha256":"PPM_SHA","file":"frames/f00000000.ppm","pts":12,"time_base":[1,1000],"frame_size":[1280,720]},
  "source_png_sha256":"EXACT_NATIVE_EQUIVALENT_PNG_SHA",
  "occurrence_review_evidence_sha256":"PRIVATE_ACTUAL_OCCURRENCE_REVIEW_RECORD_SHA",
  "reviewed_occurrence_binding_attested":true
}
```
The locator must be the exact complete native receipt locator (illustrative values above are not actual observations). Keep genuine independent occurrence binding evidence. The digest is a caller-attested private review record commitment; the index verifies local artifacts, pixel hashes, locator/scope integrity and recorded report envelope/count consistency, **does not independently replay diagnostics, inspect those private external human review records, re-decode source video, authenticate provider or prove that any reported value/result/review is true**. Use original component validators for substantive review, annotations, detection, linkage or interpretation. Do not generate report artifacts merely to obtain apparent coverage.

## Coverage, conflicts, and access

The caller explicitly lists expected artifact *types* for this discovery pass. For every originally selected exact occurrence the index enumerates available and missing expected kinds, artifact references, exact native locator and native raster/PNG digests. Multiple reports of the same kind are distinct frozen artifacts, not votes or independent observations. Counts concern artifact presence only: `missing` means no listed eligible attached report of that kind, never an empty field/slot, false negative, failed model or proof that no other records exist. Not corpus completeness, source-time coverage, model accuracy, field availability, or match identity.

Recorded flags summarize only the report statements: reference misses, independent HUD reading conflict, shared review lineage, track disagreement/reuse, terminal compatibility deficit. A partial or withheld report can be present; its recorded coverage/status remains explicit. The index emits no raw field values, individual prediction/review rows, body/image geometry labels, canonical identity, action/event/timeline facts, claim overwrite or inferred temporal clocks. Exact source pointers, private relative report paths and PTS are retained for the authorized local agent to locate artifacts; output must remain in the private evidence workspace.

## Verification

Six generated tests pass. Actual original VFR FFV1 video has nonzero presentation start, unequal source gaps, and two distinct occurrences of exactly repeated RGB pixels; actual native indexing/extraction and body-intake file production performed under explicit generated grant. Synthetic illustrative downstream report envelopes (not actual gameplay or computed detector findings) exercise per-occurrence presence/missing, repeated raster detachment, native pair and cross-layer flags, region/stage scope, export-wide track and detached terminal; duplicate report pins/path escapes, modified report bytes, mismatched native locator and still source/ROI linkage, original body PNG/intake receipt corruption, scope confusion and internal HUD discrepancy-count mismatch rejected. Tests explicitly verify raw mock HUD value not echoed. No actual footage, review claims, training or performance gains.

Pinned body-intake dependency `../temporal-body-intake/body_intake_bridge.py` SHA-256 `639a3f7f610be9bb2059c2d09e85c0ec3ba60bf3cd87e30a5ba87fa782d85395`; its lower-level pins are also checked. Only source, documentation, and generated-fixture tests included.
