# Exact native HUD reading ↔ Atlas still claim contradiction diagnostic

The Atlas temporal store already preserves explicit alternative/conflict/lineage records; the still evidence sidecar separately validates source-local claims and supersession without assigning a game clock. The native temporal review brackets validate reviewed scalar readings at exact decoder occurrences. This **additive read-only join** locates a narrow cross-layer discrepancy when the two existing artifacts address the same native source occurrence, actual visible HUD region, own-player context, and same semantic scalar field.

It is not a cross-game reconstruction, merged truth database or arbitrary game-rule consistency engine. It intentionally excludes board unit counts, terminal API facts, inferred state/events, identity, score thresholds, date or patch equivalences, other subjects, differently cropped evidence, and approximate value/ROI matching. Terminal records have no native HUD occurrence and are not eligible. No clocks are assigned to Atlas still claims. The comparison is retrospective and never promotes one claim over another.

## Use with existing validated artifacts

Authorized local diagnostic data or original generated fixtures only. Requires Python 3.12, Pillow and the existing Atlas/native decoder/registry dependencies. Use the original **single** native frame export receipt, its exact timestamp-reviewed native index, an independently prepared native HUD review document using the existing `review_brackets` format, and the exact source-local Atlas still release. Currently this adapter rejects batched shard receipts because the single exact reviewed index digest is a mandatory join key. Keep the source-local still's actual unrotated RGB PNG (its decoded pixels must byte-match the original canonical native PPM frame). A repeated identical native raster anywhere in the original reviewed index is excluded conservatively: byte equality alone cannot disambiguate multiple presentation occurrences. Do not derive timestamps merely from pixels, source families, a screenshot date, or terminal metadata.

Predeclare the sidecar link between the two already reviewed layers. The binding format:
```json
{
  "schema":"tftleopard-hud-cross-layer-binding/1",
  "scope":"same_native_occurrence_own_visible_literal_hud_diagnostic",
  "source_export_sha256":"ORIGINAL_RECEIPT_SHA",
  "index_sha256":"ORIGINAL_REVIEWED_INDEX_SHA",
  "temporal_review_sha256":"PINNED_NATIVE_HUD_REVIEW_SHA",
  "still_release_sha256":"EXACT_ATLAS_STILL_RELEASE_SHA",
  "locator":{"frame_id":"f00000000","source_sha256":"NATIVE_PPM_SHA","file":"frames/f00000000.ppm","pts":27,"time_base":[1,1000],"frame_size":[1280,720]},
  "still_png_sha256":"EXACT_STILL_PNG_SHA",
  "still_subject_id":"EXACT_ATLAS_HUD_SUBJECT",
  "field":"economy.gold",
  "roi_xyxy_px":[20,40,60,70],
  "roi_rgb_sha256":"EXACT_NATIVE_RGB_CROP_SHA",
  "native_occurrence_evidence_sha256":"PRIVATE_OCCURRENCE_BINDING_RECORD_SHA",
  "temporal_review_record_sha256":"PRIVATE_READING_REVIEW_RECORD_SHA",
  "independent_semantic_context_review_attested":true,
  "claim_lineage":[
    {"claim_id":"EXACT_ATLAS_CLAIM","evidence_id":"EXACT_ATTACHED_PIXEL_EVIDENCE",
     "review_record_sha256":"PRIVATE_STILL_REVIEW_RECORD_SHA","ancestor_review_sha256s":[]}
  ]
}
```

Invented illustrative locator/values only. Use actual complete native locator. The only permitted fields are the existing reviewed literal HUD scalars `phase.round_raw`, `lobby.level`, and `economy.gold`; require own view both in the still sidecar and index, visible gameplay planning/combat (not terminal/postgame), same semantic HUD region independently verified by reviewer, subject kind `hud_field`, native pixel evidence `hash_basis:raw_rgb`, exact ROI coordinates and digest. Do not coerce OCR display text or infer aliases between fields. If a known literal falls outside either existing field schema’s defined domain, exclude as a schema-domain mismatch, not a gameplay contradiction.

The binding's lineage list must cover **every** claim under the exact chosen still subject/field with the same exact ROI/raw RGB evidence, including hidden/unknown, superseded, machine candidate and source-context claims. Claims with a different ROI or non-comparable/digest-unavailable evidence are counted as excluded; they cannot be silently joined by field name. Each manual/adjudicated claim needs its exact private review record digest and all known ancestor review digests. Supersession links must carry forward original review ancestry; cyclic or incomplete in-scope supersession fails closed. For machine/context-only claims use null review record and empty ancestry, never imply human review. Additional private occurrence / temporal reviewer evidence hashes are caller attestations; the tool validates source pixels, exact crop and existing document structures, not human independence or semantic truth, identity of a real reviewer, or whether the private review record contents prove the claim. Provide real review evidence, not fabricated hashes. Same reviewer (case/Unicode normalized) or reused underlying temporal review lineage does not count as independent confirmation even when values agree.

```sh
python -m unittest -v test_cross_layer.py
python cross_layer.py --receipt PRIVATE_EXPORT/receipt.json --receipt-sha EXACT_EXPORT_SHA \
  --index PRIVATE_REVIEWED_INDEX.json --index-sha EXACT_INDEX_SHA \
  --temporal PRIVATE_NATIVE_REVIEW.json --temporal-sha EXACT_TEMPORAL_REVIEW_SHA \
  --registry PRIVATE_GRANTS.sqlite --grant-id ACTIVE_GRANT \
  --still-png PRIVATE_STILL.png --still-release PRIVATE_ATLAS_STILL.json --still-release-sha EXACT_STILL_RELEASE_SHA \
  --binding-file PRIVATE_BINDING.json --binding-sha EXACT_BINDING_SHA > PRIVATE_CROSS_LAYER_REPORT.json
```

Use `--include-fixtures` only for generated fixtures; real data require active local analysis grant and private diagnostic Atlas scope. All input commitments must match exact bytes, original canonical PPM header/body and decoded PNG RGB bytes, exact native occurrence locator and independent temporal review. Both layer validators are reused. Rechecks active grant at end. Does not infer training, benchmark, media distribution, or other permissions.

## Read the private diagnostic

Each comparable still claim remains separately represented, with both original statuses and values, exact-literal equality if both known, and one comparison category. Independently reviewed direct visible text plus known temporal reading at the same verified crop can agree or conflict. Hidden or unknown remains withheld; machine/context candidates never become contradictions or accepted facts. Superseded still observations are preserved separately, and any shared-review lineage, unresolved parent scope, or incompatible field-domain claim cannot count as independent evidence. Duplicate review ancestry is counted and flagged; counts are rows, not independent population samples or votes. No automatic correction, winner, temporal fact, evidence-store modification, exact event clock, or new label. Existing source-local still records retain their original temporal scope. Output is local-only and may contain sensitive values and source-local pointers; nothing is published.

## Verification

Seven original generated integration tests used a genuine original silent FFV1 RGB three-frame sequence and existing actual native index/exact frame export, current reviewed temporal bracket validator, and current Atlas still schema/builder. Tests include contradictory/equal direct readings, hidden values, separate machine candidate, same reviewer/ancestor review reuse, supersession, omitted mismatched ROI, incompatible scalar schema domains, terminal field refusal, forged PTS, actual repeated raster ambiguity, missing comparable claim lineage, exact ROI and native pixel tamper and fixture authorization. Review content is generated illustration, not real gameplay truth. No real footage or model improvement.

Pinned existing dependencies: `../still-evidence-atlas/still_contract.py` SHA-256 `55d80df3cc8dbc58a92c7e89eb80cc3e1ec0692c9ef18461f80351b18310870c`; `../temporal-native-frame-bridge/native_frame_bridge.py` SHA-256 `3a30c1bd9b80ed06b43f23b8d43828d8796a2e68ebd48fd0320768fe8ce595a8`; `../temporal-review-brackets/review_brackets.py` SHA-256 `ccf64c9627d19bd1029dee9cab389051d772be672235a1962dc7f55d23c52ea9`; Atlas core `tft-intelligence/workstreams/schema/contract.py` SHA-256 `03f35d844ce441014ee0be4a590326e754bffb2e045f9c367ceb90938c1b5b62` and `checks.py` SHA-256 `7eb4ea5468a84ee86e1959f1462280ee118eaa2b114b2b725e66aa753d2816e7`.
