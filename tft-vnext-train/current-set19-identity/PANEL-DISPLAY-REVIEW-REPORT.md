# Manual panel header and equipment-display two-review supplement

Separate addition to local annotation review (no modifications to that reviewer or any prior frozen model/evaluator). Only exact source-local, manually reviewed **printed display** facts are represented. No automatic recognition, item identity, world inventory, unit upgrade tier, body ownership, deployment or time relation. Both independent supplied reviewer records and display supplements are hash-bound to the exact original raster/manifest, native RGB boxes and review source. Reviewer IDs are supplied by local human operators and not an independent authentication service.

## Workflow

1. Use `annotation_review.py` to create two reviewer-specific base panel/body reviews for the exact same source. Save under the private source base directory. Keep source manifests and reviews immutable; never append new source scenes to a manifest associated with already-saved reviews. Start another immutable batch manifest instead.
2. Generate a blank display draft for each reviewer. The proposed slot indices are not asserted as visible or complete:

```bash
python annotation_panel_display.py --base PRIVATE_ROOT --manifest PRIVATE_ROOT/batch.json template \
  --slot 0 --slot 1 --slot 2 --output PRIVATE_ROOT/left-display-draft.json
```

Review independently. Edit draft with native half-open source pixel boxes (using the same local screenshot coordinate system as base review). Header: `visibility` one of `visible`, `partial`, `hidden`, `unknown`, `bbox_xyxy_px` (required only for visibly asserted evidence; never for hidden/unknown), `visible_pip_count` explicit 0–5 only if completely visible. For `slot_layout`, set `expected_visible_slot_indices` only when known; `complete_expected_layout_reviewed:true` is the reviewer's assertion that visible display layout extent/expected indices are known. Each `slots` row contains `slot`, `visibility` one of `visible_occupied_icon`, `visible_empty_slot`, `partial_or_occluded`, `unknown`, and native `bbox_xyxy_px` (required for occupied/empty/partial, null for unknown). An explicitly viewed empty display slot is not missing inventory. Do not label an occluded square as empty or claim count from pixels outside a reviewed panel. No item names or underlying holder fields are accepted.

3. Record both independently and compare:

```bash
python annotation_panel_display.py --base PRIVATE_ROOT --manifest PRIVATE_ROOT/batch.json record \
  --review PRIVATE_ROOT/left-base.json --draft PRIVATE_ROOT/left-display-draft.json \
  --output PRIVATE_ROOT/left-display.json
python annotation_panel_display.py --base PRIVATE_ROOT --manifest PRIVATE_ROOT/batch.json record \
  --review PRIVATE_ROOT/right-base.json --draft PRIVATE_ROOT/right-display-draft.json \
  --output PRIVATE_ROOT/right-display.json
python annotation_panel_display.py --base PRIVATE_ROOT --manifest PRIVATE_ROOT/batch.json compare \
  --left-review PRIVATE_ROOT/left-base.json --left-display PRIVATE_ROOT/left-display.json \
  --right-review PRIVATE_ROOT/right-base.json --right-display PRIVATE_ROOT/right-display.json \
  --locale en_US --output PRIVATE_ROOT/packet.json
```

Both review docs and either display supplemental doc are exact-revalidated; native crop hashes generated from original source bytes. Consensus checks panel and per-region overlap IoU ≥0.5; retains the first exact bbox/crop hash, alternative review retained separately. Header count is literal visible glyph count, not unit star tier. Even agreement on a small glyph bounding box cannot enable the frozen automatic header candidate unless *both* reviewed full header regions contain its specific source-native strip. Both reviewers must independently agree complete expected slot indices, all corresponding slot states explicitly visible occupied or visible empty, geometry agree, and no extra/missing slots; only then known visible count and complete **screen-display** group emitted. Partial, unknown, missing, geometry/status discrepancy or unattested expected layout prevents total count; visible jointly observed occupied lower bound is separate. Explicit zero needs reviewed empty slots, not absence of pixels. No automatically assumed expected count (including three). Duplicate/overlapping/outside-panel ROI or hidden geometry rejected.

## Agent-ready export, no manual schema conversion

One private `packet.json` includes exact review input relative references+SHA, source and scene/upgrade metadata, literal header/count/slot state, discrepancy lists, `panel1280_review` compatible with existing stricter `panel1280_source_contract.run_source` (exact expected visible slot indices, crop digests, reviewer keys), `panel1280_candidate_row` shaped for the earlier panel1280 prospective evaluator, `selected_panel_evidence_record` compatible with existing Atlas adapter (manual visible pips and complete display count only), `palette_query_panel_review` and `palette_query_body_proposals`, and the base source-local relation consensus. Portrait visibility remains unknown: this supplement does not fabricate complete portrait pixels. Complete body competitors are never inferred. Native1280 candidate row is withheld on unsupported dimensions; manual screen observations can still be stored separately. Capture ownership, canonical identity, tier and temporal relation all remain null.

Compile one or more packet rows directly:

```bash
python annotation_panel_display.py --base PRIVATE_ROOT --manifest PRIVATE_ROOT/batch.json compile \
  --packet PRIVATE_ROOT/packet.json --output PRIVATE_ROOT/candidate-input.json
```

For evolving datasets, keep each batch manifest frozen rather than mutating its original digest. `batch-list.json` is an array of objects `{ "manifest": "batch-01/sources.json", "packet": "batch-01/review-packet.json" }` relative to one common authorized root. Compile across those immutable batches:

```bash
python annotation_panel_display.py --base PRIVATE_ROOT compile-batches \
  --batch-list PRIVATE_ROOT/batch-list.json --output PRIVATE_ROOT/candidate-input.json
```

The output is a private `rows` manifest with exact source file relative to the common base, native dimensions/group/locale, reviewed literal/display values and candidate gate input. It can be consumed directly by existing native1280 evaluator or stricter adapter without retyping format (benchmark runner still requires an independently frozen model/source protocol and correct exclusions). Each packet is recomputed from its exact original four review documents and manifest; any packet mutation rejects. Exact duplicate raster and repeated declared group+scene reject, and same-scene resolution-upgrade rows reject by default. Explicit `--allow-same-scene-resolution-diagnostics` is solely for a separate paired resolution diagnostic, never prospective independent scoring. Source group, declared distinct scene and packet/reference hashes retained. A one-raster session cache avoids repeated decode/PNG work but rehashes original file at every access; returns image copies and resets between packet rows. No source records uploaded or public.

## Verification and scope

14 generated contract tests passed: independently agreed literal slots/pips, partial count withheld with lower bound retained, disagreeing status/pips, explicit zero, missing/unattested layout, header full-strip guard, overlapping/out-of-panel ROIs, hidden counts, tampered crop, same reviewer rejection, unchanged and tampered packet compilation, zero glyph count, immutable multi-batch merge, same-scene upgrade quarantine, exact cache copy/hash behavior, and blank template defaults. Tests share multiple cases in individual checks. Actual CLI template → two independent fixture records → compare → compile smoke passed on one original generated native1280 image, and generated output consumed by stricter source contract and existing Atlas literal/visible display graph. These are software/format checks, not a visual OCR, item-recognition, annotation agreement or temporal model accuracy benchmark. Actual gameplay sources 0, actual model vision inference 0, item or body canonical assignments 0. Generated fixture images and private review rows omitted from release.
