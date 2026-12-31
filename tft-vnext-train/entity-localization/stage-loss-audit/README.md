# Where did known body-reference support disappear?

An additive offline body-proposal stage ledger. Existing [spatial rank](../spatial-rank-audit/README.md), radial and anchor-profile audits compare final/pool ceilings, but do not establish an immutable per-proposal lineage through independent inference stages. This diagnostic compares the same private reviewed geometry against explicitly recorded raw, rank/cap, classification and NMS/final snapshots. It exposes whether geometric support disappeared before ranking, during filtering or after refinement/suppression without pretending that a box proves a champion identity. It is not a detector, training path, tracker, or qualification gate.

## Freeze the source and local review

First use the [partial-region audit](../partial-region-detection-audit/README.md) to freeze original source/intake, exact independent geometry reviews, native ROI, masks, model commitment and operating point **before predictions**. Keep the original private receipt and exact hash. This adapter re-runs receipt validation and rechecks the native source bytes and ROI commitments. Only authorized local retrospective diagnostics or generated software fixtures. No source rights inferred; no actual source or output is published.

Predeclare a separate private stage plan and independently pin its exact bytes before inference:

```json
{
  "schema": "tftleopard-body-stage-plan/1",
  "scope": "caller_attested_frozen_pre_prediction_stage_audit_only",
  "region_freeze_sha256": "EXACT_REGION_FREEZE_SHA",
  "identity_review_scope": "none",
  "identity_reviews": []
}
```

Geometry support alone never compares identity. Optional independently established direct visible-name review scope is `independent_direct_visible_name_review_not_geometry_inference`. Only for independently reviewed, visually associated name evidence (not resemblance or the model’s output), an entry gives `reference_index` selecting the exact frozen left-review box (zero-based); exact model-namespace `exact_candidate_key`; `visible_name_box` in native integer pixels; `rgb_crop_sha256` of that exact native RGB crop; and `separate_review_evidence_sha256` for the private record establishing the visible name, exact namespace/build mapping, and unambiguous association to this reference. Missing identity review entries stay unknown. The adapter checks crop bytes and reference index; independence, mapping and the review record's substantive truth remain caller-attested, not automatically validated. Never derive a key from terminal metadata or classifier predictions. This independent record and stage plan must be fixed before viewing predictions.

## Capture a complete frozen stage trace

Trace envelope (all digests actual, not the placeholders below):

```json
{
  "schema":"tftleopard-body-stage-trace/1",
  "scope":"frozen_stage_snapshots_with_reported_dispositions",
  "stage_plan_sha256":"EXACT_PLAN_SHA",
  "region_freeze_sha256":"EXACT_REGION_FREEZE_SHA",
  "source_sha256":"EXACT_ENCODED_SOURCE_SHA",
  "native_rgb_sha256":"EXACT_RGB_SHA",
  "frame_size":[1280,720],
  "model_manifest_sha256":"EXACT_FROZEN_MODEL_SHA",
  "stages":[]
}
```

All four snapshots must appear in order: `raw`, `rank_cap`, `classification`, `nms_final`, even when empty or a genuine pass-through. Each:
```json
{
  "stage":"raw",
  "rows":[{"id":"p0","box":[20,40,60,90],"identity_candidate":null}],
  "dispositions":[]
}
```
Native finite half-open body-proposal boxes only (integer or actual float coordinates, not remapped markers). The candidate ID identifies an immutable geometry version; raw and rank geometry never carry identity. The optional classifier-emitted string is a hypothesis, never a canonical label. Every parent at every transition must have exactly one disposition and each child be produced exactly once. Use:
- `{"parents":["p0"],"child":"p0","reason":"keep","suppressor":null}` for unchanged exact geometry. Classification can attach a candidate key/null to an existing candidate without geometrical change. Other stages cannot change same-version identity.
- `drop_rank_cap`, `drop_classification`, `drop_final_filter` consume one parent with null child and null suppressor at the corresponding stage.
- `suppress_nms` consumes one parent, null child and explicit suppressor ID that remains in final output.
- `refine` consumes one parent and creates a new ID/geometry. `merge` consumes multiple parents and creates one new ID. These are allowed only at classification/final, not rank. No old ID recycling or implicit parent splitting. A final merge cannot invent a name; a final refinement may preserve only the original hypothesis or null.
Clear explanation of stage reasons comes from the instrumented pipeline, not from matching; a caller could construct a structurally consistent trace falsely, which is why execution provenance and prefreeze chronology are separate prerequisites. This contract does not verify NMS internals or a model binary from a hash or infer unstaged causal reasons.

Run from this directory:
```sh
python -m unittest -v test_stage_audit.py
python stage_audit.py --intake private/intake.json --source-root private/images \
  --left private/first.json --right private/second.json \
  --region-seal private/freeze.json --region-seal-sha EXACT_REVIEW_SHA \
  --plan private/stage-plan.json --plan-sha EXACT_PREFROZEN_SHA \
  --trace private/stage-trace.json --trace-sha EXACT_TRACE_SHA > private/aggregate.json
```
Python 3.12/Pillow for audit; NumPy and SciPy additionally needed for the generated-only instrumentation test. No network. At most 256 candidates per stage, 128 reviewed references by underlying contract. Do not truncate an unbounded trace or silently omit a filtered proposal.

## Reading the ledger

For each stage, form the bipartite graph of proposal boxes and known references with IoU≥1/2; use rational decimal coordinate arithmetic and maximum one-to-one matching. Report both:
- maximum distinct one-to-one known reference matches and misses;
- loose ceiling: each known reference that overlaps at least one proposal, **ignoring competition for distinct proposals**. One merged candidate may geometrically support two neighboring references, yielding loose=2, distinct=1.

An alternating-path computation from the unmatched reference vertices identifies which references are matched in every maximum-cardinality assignment. Other compatible references might be left unmatched by a different maximum assignment. This retains ambiguity instead of picking arbitrary ties as lost bodies. Report first snapshot with no compatible box, first snapshot without guaranteed matching, and recoveries where support returns. A refinement can restore support; an assignment can reassign another candidate. These observations are descriptive, **not proof that this particular object was lost by the reported filter**. The explicit stage dispositions separately count rank/cap drops, classification drops, refined/merged parents and suppressed proposals. Do not equate the number of removed proposals with the number of lost actual bodies.

Optional candidate-name comparison reports correct/wrong/unknown only where the reference has independent reviewed exact identity and the geometry edge is mutually unique (one candidate for that reference and one reference for that candidate). With ambiguous or absent links, withhold comparison. Identity unknown/missing ground truth remains separately counted. This is not full champion recognition accuracy, and it does not attribute identity from the geometry.

All partial references get known-reference support counts only; no unmatched-prediction FP/precision claims. If and only if the original region is independently exhaustive and every final box is native integer geometry, provide a separately labeled [regional audit](../partial-region-detection-audit/README.md) of the already-retained final proposal set. It does not reapply an invented score threshold; uses an all-retained score of one and threshold zero solely to pass final geometry to that existing counting function. If any float geometry remains, no rounding and no regional FP report. The original partial-region rules still exclude ignore masks, unknown/border/outside pixels. No whole-frame AP, TN count, identity admission, training or qualification claim. Aggregate report has no proposal/reference names, source paths, per-object records or coordinates.

## What is actually instrumented?

`fixture_adapter.py` is deliberately **generated-fixture-only**. It wraps the existing old synthetic chromatic-marker baseline `../localize.py`: actual `get_candidates`, original `baseline_box`, original boolean objectness filter, and actual score-ordered marker-IoU suppression (0.45) logic. This simple path has no rank cap, regression or champion classifier, so rank is pass-through and identity unknown. It checks reconstruction against the actual complete `localize.detect(...,baseline=True)` output, not an approximate expected subset. No production body detector was modified or genuinely instrumented on gameplay. The trace contract is available for future separately approved offline diagnostic capture; it does not promise stage logs exist where the historical inference path never recorded them.

Eight generated tests passed, including source-bound review/plan/name-crop/model tamper; merged neighboring references; rank cap; duplicate suppression; versioned refinement recovery; wrong candidate vs abstention; missing/changed/stale lineage; actual synthetic marker baseline output parity; and all 512 three-by-three bipartite graphs compared against exact exhaustive maximum-assignment oracle (including which references are guaranteed). No real game media, held-out performance, new training or model gains.

Pinned dependencies:
- `../partial-region-detection-audit/region_audit.py`: `50a5afbf02761c3cc4b0a81af33e3c1aa941a53ca283cd52c7a51ce8889ecdc6` (it in turn checks original review/contract pins).
- `../localize.py`: `06015248c967dac63efbb6fc8110b8a9a98768b1a6ce158174ebb0aa6a97a15a` (generated-only fixture adapter).
