# Partial / masked region body-proposal diagnostic

A bounded supplement to the existing body pipeline, not a new training label contract. The existing independent-review merge correctly refuses partial, masked or sub-frame labels for the supervised full-source path; the supervised detector's full exhaustive scoring must remain unchanged. Partial diagnostic references can measure how many explicitly reviewed boxes are matched, but unmatched proposals are **not automatically false positives**.

The official [Open Images detection evaluation protocol](https://storage.googleapis.com/openimages/web/evaluation.html) distinguishes verified class labels from unannotated classes and treats group-of cases specially. The principle used here is narrower: don't assign an error based on absence of review. This is not its mAP metric or COCO crowd evaluator.

## Before inference: independently freeze the exact local review

Use the existing body intake and both independent source-bound `review_receipts.py record` files, with a third distinct adjudicator. Freeze the diagnostic operating point and review **before viewing predictions**. The review pair must agree on native ROI, coverage, scene, explicit-empty status, every ignore rectangle/reason, number of known bodies, mutually unique IoU≥0.5 pairing, kind, visibility and zone. Disagreement blocks the audit; do not pick the more favorable annotation. Keep the original review files private. The selected known boxes are the exact left review boxes, not a new fused geometry.

One class only: `visible_body_region`, the existing broad detector category (visually present ordinary and neutral body boxes, not champion identity or board ownership). Explicitly review the entire declared ROI for this broad class before setting `coverage: exhaustive_visible`. When only selected visible labels were drawn, use `partial_diagnostic`; this supplies **zero negative support** regardless of ROI. For uncertain, overlapping/crowded indistinguishable bodies, use the existing `ambiguous_actor` ignore reason; occluded, overlay and unreviewable reasons are also supported. Mask clipped/uncertain bodies that extend across the ROI's edge, not falsely label them absent. Keep every distinct resolved known body fully inside the ROI and separate from ignored pixels, as mandated by the original geometry contract. Only claim verified empty where exhaustive visible review supports the empty assertion (the mask/outside still has unknown body presence).

Local exact material only: static unrotated native PNG/JPEG; exact encoded source and decoded native RGB digests, exact frame size, raw RGB crop SHA-256 for ROI and each chosen reference/ignore rectangle; no resize or screen coordinate inference. The freeze binds the intake, both review files, native raster, class, threshold, IoU, model manifest, and rights evidence hash. It uses the original independent receipt validator and does not alter rights, partitions or training data.

From this directory (Python 3.12 + Pillow; existing receipt/intake dependencies):

```sh
python -m unittest -v test_region_audit.py
python region_audit.py --intake private/intake.json --source-root private/images \
  --left private/first.json --right private/second.json freeze \
  --adjudicator THIRD_REVIEWER --model-manifest-sha256 MODEL_MANIFEST_SHA \
  --rights-evidence-sha256 PRIVATE_ACTUAL_RIGHTS_RECORD_SHA \
  --scope authorized_local_postgame_diagnostic --threshold-milli 500 \
  --confirm-independent-review-before-predictions private/freeze.json
```

Use `generated_software_fixture` scope only for original synthetic material. This is a self-attested rights/review record, not a grant or trusted timestamp. Model/rights evidence SHA-256s are commitments supplied by the caller, not authenticated by this adapter. Preserve rights evidence and actual model artifact for external verification. Do not use data not authorized for local postgame evaluation. Preserve the exact freeze SHA-256 independently **before predictions**, e.g. in the private frozen protocol log. No cryptographic proof of temporal order or actual independent humans is implied. A newly constructed freeze after viewing predictions does not qualify.

## Score one complete frozen proposal trace

Trace JSON:
```json
{
  "schema": "tftleopard-frozen-body-proposals/1",
  "scope": "raw_frozen_single_class_geometry_predictions",
  "frozen_review_sha256": "EXACT_PINNED_FREEZE_SHA",
  "source_sha256": "SOURCE_SHA",
  "native_rgb_sha256": "RGB_SHA",
  "frame_size": [1280,720],
  "model_manifest_sha256": "MODEL_MANIFEST_SHA",
  "predictions": [
    {"class":"visible_body_region","bbox_xyxy_px":[20,40,60,90],"score":0.8}
  ]
}
```

Invented example only; use actual model's unfiltered native integer half-open proposals and original score (finite 0–1). An empty prediction list is explicit; do not fabricate scores or round/clip/rescale boxes after the run. The predeclared threshold is milliunits/1000 (500 means ≥0.5). Freeze and trace must be separately pinned; changing either review, ROI, mask, policy, source or trace after pinning rejects rather than rescoring a different subset.

```sh
python region_audit.py --intake private/intake.json --source-root private/images \
  --left private/first.json --right private/second.json audit \
  --seal-file private/freeze.json --seal-sha ORIGINAL_PREFROZEN_SHA \
  --trace-file private/trace.json --trace-sha FROZEN_TRACE_SHA > private/aggregate.json
```

Bounds: at most 128 known boxes, 128 ignore rectangles and 256 proposals; reject oversized rather than silently truncate. Recomputes review/source commitments from actual original files at score time. Only local aggregate counts and artifact commitments are emitted, not source paths, images, individual boxes, reviewer identifiers or chosen matches. No private outputs should be published without authorization.

## Interpretation and conservative tie breaking

1. Match retained predictions one-to-one to known reviewed boxes with native IoU≥0.5 (integer area test, no float tolerance). Use maximum cardinality, not independent per-box hits or greedy matching. Among equal-cardinality assignments prioritize matching those predictions whose *entire* rectangle lies in an exhaustively reviewed ROI and touches no unknown area. This makes the counted unmatched exhaustive-region FP count a conservative minimum under the observed compatibility graph (not proof of a particular matched identity). Tests verify both optimization priorities exhaustively for all 3×3 graphs and all priority assignments.
2. Count known references matched/missed. Even a matched prediction crosses unknown/outside pixels in some cases; matched region subcounts preserve that distinction. Match fraction is conditional on **selected known refs** and null if no known refs. It is not overall recall for partial evidence.
3. Unmatched proposals in the wholly contained, unmasked, exhaustively reviewed region are counted as FPs for this one supported class and operating point. If a proposal instead crosses the ROI border, is wholly outside, intersects an ignore mask (any positive-area overlap, including crowded/ambiguous/unreviewable areas), or lies in a partial review, classify it in that unresolved subgroup, never FP or TN. Classifications are mutually exclusive in that listed priority: outside, crossing, mask, then exhaustive/partial. A geometric edge touching a mask with zero overlap is not inside the mask.
4. Any unmatched proposal having an eligible IoU≥0.5 edge to a known box is **duplicate-like**, an explanatory subtype under one-to-one competition, not confirmed duplicate identity. Duplicate-like proposals only contribute to FPs if their own region eligibility holds; elsewhere retain unresolved duplicate-like count. Explicit empty assertion reports whether any attributable unmatched FP exists in the reviewed area; no attributable FP does not establish a frame true negative.

No whole-image precision, AP, TN count, class identity, training/qualification acceptance or production runtime inferred from partial labels. User can inspect masked/unreviewed vs attributable error counts rather than laundering unknown proposals into performance statistics. Existing supervised gate and model unchanged.

## Verification

11 original generated tests passed: exact independent-record and native RGB crop/source hash integration, partial and verified-empty sub-ROI modes, unknown ignore/crowd analogue, duplicate-like proposals, ROI border/exterior and mask touch cases, exact IoU boundary and competing reference assignments, all 512 three-by-three bipartite graphs × 8 priority assignments verified against independent exhaustive enumeration, changed masks/receipts/model/source bytes, distinct reviewer and ambiguity checks. No actual game image, private benchmark, measured gameplay gains or new real labels.

Runtime dependencies pinned in the adapter: `../body-review-receipts/review_receipts.py` SHA-256 `7b180ffff0a632f69aa571d107661670455cacdf1bc6811f721b4222b3c53865`; `../body-training-contract-v2/contract.py` SHA-256 `7441aabe6c7dbccaaee445850321588247e13e340f5315af07a520e33c579d8f`.
