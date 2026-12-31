# Private body-only independent review receipts

The current selected-panel annotation UI intentionally produces frame-local proposals and incomplete competitor coverage; it cannot certify exhaustive body-training annotations or negatives. The v2 body intake creates an unapproved draft with no reviewer or empty-frame claim. Previously the operator had to edit manifest rows manually to bridge that gap, and the original geometry validator does not reject two boxes with exactly the same coordinates.

This additive command creates source-bound independent review receipts from manually reviewed native body boxes. It refuses duplicate rectangles, mismatched groups/source bytes, partial or ambiguous pairs and repeated reviewer aliases under case/whitespace/Unicode compatibility normalization. It does not change the original trainer or grant rights. The helper has no network, audio, automated detection, GUI or identity inference. Use existing private box-labeling software or edit a geometry JSON only; this is a CLI review/sealing path, not a replacement for a visual editor.

## Workflow

First create and retain a private intake manifest with the existing `../body-training-contract-v2/intake.py`. Resolve source/recording group assignments and training-rights attestations independently. Do not modify this exact manifest after reviewers start; changes invalidate prior receipts. Generate one unreviewed template per reviewer/source:

```sh
python -B review_receipts.py intake.json private-images template source-EXACTID first-draft.json
```

Use actual private source pixels, not machine predictions or the other reviewer's work. Complete the geometry draft with all required fields:

```json
{
  "scene": "gameplay",
  "coverage": "exhaustive_visible",
  "review_region": [0, 0, 1280, 720],
  "verified_empty_actor_region": false,
  "bodies": [
    {
      "bbox_xyxy_px": [450, 210, 491, 288],
      "kind": "visible_actor",
      "visibility": "clear",
      "zone_hint": "field"
    }
  ],
  "ignore_regions": []
}
```

The JSON above is illustrative invented geometry, not an actual annotation; use the exact native size and your own observed boxes. Native half-open body rectangles exclude shadows, nameplates, avatars, props and UI. Every visible actor in the full source must be covered. Bench zone is source-local only; use unknown when unsupported. For explicit visible neutrals, provide neutral_evidence_note. Partial visibility of a visible body is distinct from partial coverage of the image. Use `partial_diagnostic` and/or ignore regions when exhaustive full-frame review is infeasible. Do not force a label or mark unresolved space empty. A blank template asserts neither scene nor emptiness.

Record independent first and second reviews as separate files (repeat for each source, with the second reviewer working without the first review):

```sh
python -B review_receipts.py intake.json private-images record source-EXACTID reviewer-one first-draft.json private-review-one.json
python -B review_receipts.py intake.json private-images record source-EXACTID reviewer-two second-draft.json private-review-two.json
```

The command rechecks exact intake bytes, source hash and dimensions, strict geometry fields and the original contract's diagnostic validation. No rights record is changed. Reviewer IDs are self-attested, not cryptographically authenticated or actual proof of independence. Keep raw files private with access separated from the model and other reviewers.

A different human adjudicator inspects both independent records against the source and may explicitly accept their unambiguous agreement:

```sh
python -B review_receipts.py intake.json private-images merge \
  --pair private-review-one.json private-review-two.json \
  --adjudicator reviewer-three --confirm-independent-review-and-adjudication \
  reviewed-manifest.json private-adjudication-receipt.json
```

Repeat `--pair FIRST SECOND` for every intake row. Exact intake, source ID/hash/size and review receipts must match. Both must explicitly confirm exhaustive, full-frame coverage and agree on scene and empty/nonempty assertion. For positives, the candidate boxes must have mutually unique IoU ≥ .5 correspondence, with matching kind, visibility and zone. No rounded average or guessed geometry: the resulting labels use the left review's original exact boxes and explicitly null identity/owner/cell, and the proof preserves both review digests and paired indices. If there is any disagreement, unresolved/ignored region, or unused source, the merge stops; re-review independently or retain the frame as diagnostic only. A geometric match does not prove truth and a successful merge does not verify real independence or underlying rights.

The output manifest remains compatible with v2, including the original partitions, rights, source grouping and provenance. `review_status: adjudicated` represents the caller's explicit adjudication confirmation after consistency checks, not automatic independent evidence. Keep the exact intake and both reviews alongside the separate receipt, which pins the resulting manifest bytes. Do not rewrite rights after sealing without documenting and redoing the relevant receipt. Output files are exclusive; if an interrupted write leaves one file without its companion, do not treat it as a complete adjudication. The existing v2 validator is still authoritative for full-manifest group, SHA, near-duplicate and real-source rights checks. It will reject an unapproved reviewed manifest. No source can enter v2 supervised data merely because of this command.

## Verification

```sh
python -B -m unittest -v test_review_receipts.py
```

18 original generated-fixture tests pass. The old diagnostic contract's duplicated-positive case is exercised directly, followed by rejection in this tool. Tests also exercise strict native geometry, right/left agreement, duplicate reviewer aliases, same adjudicator alias, source tampering, intake revisions, mixed source IDs, partial and ambiguous geometry, review count discrepancies, no overwrite, and complete pair coverage. The real subprocess CLI roundtrip records four independently named illustrative reviews, requires explicit adjudicator attestation, and verifies receipt SHA against the saved manifest. Explicitly generated-only original rights allow actual existing v2 validation/COCO export (one positive body and one explicitly reviewed empty frame); default unapproved intake remains blocked. These are generated software fixtures, not actual separate human reviews or certification of real game sources, training gains, or benchmark results.
