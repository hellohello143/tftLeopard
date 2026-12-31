# Local frozen HUD benchmark V2.2: evidence-backed qualification

This immutable revision addresses independent review findings in V2. V1 and V2 remain exact historical artifacts. Use V2.2 for new qualification work; its schema is `leopard-local-hud-benchmark/2.2`. The current authoritative aggregate evaluator is `evaluate_gate_v22.py`; older V2/V2.1 checkers are retained for historical compatibility, not for V2.2 qualification. The user's 95% readable-field correctness and 100 ms warm CPU p95 thresholds are unchanged. No real footage, inference result, or independently qualified benchmark was produced in this engineering-only step.

## 1. Bind model and source ancestry before inference

All existing V2 source, permission, timestamp, model, runtime and selection receipts remain required, with the new schema. In addition:

- Each rights-ledger asset row declares exact `creator_player_group` and `capture_session`, and `asset_ancestry_evidence` exact local ref. That structured receipt has schema, `asset_sha256`, same creator/player and capture session values, `ancestry_verified: true`, reviewer ID and exact local `evidence_document`. Every frame from that asset must match its reviewed grouping. A single recording cannot be split into invented creator/session groups.
- The independently reviewed exposure audit binds exact `model_lock_sha256`, canonical `code_manifest_sha256` and `model_manifest_sha256` (artifact list digest), in addition to V2 full source inventory hash. It includes exact `prior_exposure_ledger` local ref. The ledger matches the same model pins and declares `complete_prior_exposure_reviewed: true`, `reviewer_id`, independently reviewed `evidence_document` ref, `unresolved_prior_source_count`, and `source_records` array. Each known prior real source row declares role `training|calibration|development|model_selection|previous_test_seen`, source SHA, decoded RGB SHA, parent recording asset SHA, match ID, creator/player group and capture session. Use the same reviewer-resolved pseudonymous identity system for current and prior source groups; hashes or channel labels alone do not authenticate match/creator identity.
- The ledger references a separate `model_source_history_review` structured local receipt. It binds the same exact model/code/artifact pins and canonical `source_records_sha256`, a distinct independent model-history reviewer ID (different from the exposure and prior-ledger reviewer), and `independently_reviewed_model_source_history: true`. Its `history_by_role` exactly covers all five roles with `reviewed_complete: true`, `reviewed_source_records` matching the ledger role count, `unresolved_source_records`, and exact `role_evidence_document` ref for each. The summed unresolved counts must match the ledger; exposure unresolved count cannot be smaller. Empty real-source history requires explicit ledger `reviewed_no_prior_source_records: true`, independently reviewed `zero_real_source_history_proven: true), `model_origin_scope: synthetic_only_independently_verified|data_free_independently_verified`, and exact `zero_source_history_evidence` ref. Empty self-attested history or unresolved checkpoint ancestry cannot qualify; generated fixture scope can never qualify.
- Exposure records must agree with the computed exact intersections `prior_source_sha_overlap`, `prior_decoded_rgb_overlap`, `prior_asset_overlap`, `prior_match_overlap`, `prior_creator_player_overlap`, `prior_capture_session_overlap`. Counts are distinct intersecting identifiers per dimension, not numbers of matches inferred from screenshots. Any overlap or unresolved ancestry/near-time-neighbor review blocks actual heldout inference, as does missing independent match/creator/exposure screening review. Both prediction and score re-verify all pins, joins, and receipt counts. Diagnostics on previous seen frames remain separate from this runner.

These receipts are reviewer assertions with exact file binding, not automatically authenticated evidence. An independent reviewer must actually inspect model origin/training/calibration/dev/selection evidence and source ancestry. The tool cannot prove the contents of arbitrary evidence documents are true, reconcile hidden aliases across independent ledgers, or establish rights by itself.

## 2. Positive field requires dual-reviewed original-source location

Selection plan includes exact pre-frozen `roi_support_policy`:

```json
{
  "metric": "original_source_xyxy_iou",
  "reviewer_agreement_min_iou": 0.5,
  "consensus_support_min_iou": 0.5,
  "prediction_support_min_iou": 0.5
}
```

The independently reviewed tight original-source field boxes must agree by IoU ≥0.5; a reviewed consensus box must overlap **each** independent reviewer by ≥0.5. The frozen prediction must separately overlap both reviewed boxes and consensus by ≥0.5 and have exact typed value. A known readable value with unresolved location stays in the readable denominator, but no unsupported emission earns evidence correctness. Exact value in an unrelated in-frame box is wrong for evidence-backed scoring. A withheld readable value is still an abstention miss. Value-only totals/correctness are always reported separately, not a substitute for evidence-supported correctness.

Consensus review rows explicitly mark `roi_status: reviewed|unresolved|not_applicable`; readable resolved rows retain original ROI, readable unresolved rows have null bbox, hidden/unknown have null bbox and not_applicable. Both independent readable reviewers provide their original source box. If visibility/value disagree, consensus becomes unknown (no silent reconstruction). If reviewers agree readable value but spatially disagree, consensus must explicitly be unresolved rather than inventing a location.

## 3. Hidden reason remains separate from hidden visibility

Hidden status is not erased by disagreement about reason. Reviewer rows add `hidden_reason_status: reviewed|unresolved|not_applicable`; reviewed hidden reason uses one of `own_hud_absent`, `own_hud_hidden_by_choice`, `own_hud_hidden_while_scouting`, `own_hud_occluded`, `not_applicable_postgame`, `not_applicable_other_mode`. Hidden reasons unknown/disagreed are explicit unresolved with null reason, still counted hidden. Readable and unknown have reason null/not_applicable.

Model signature retains source status, optional literal raw reason, and optional typed `visibility_reason` using the same finite vocabulary only for withheld fields. A generic null, unsupported viewport, arbitrary raw reason or mismatched reason is counted withheld but **not verified hidden routing**. Actual hidden emission is still false emission. The current V2.2 gate fails closed on unverified hidden reasons. The report contains anonymous per-primary-scene outcomes, separate all-evidence-supported frame rate (including hidden reason), and descriptive match-cluster bootstrap confidence interval when ≥2 readable match groups exist; no new confidence threshold overrides the user's numeric gate.

## 4. Physically blind prediction and independent execution receipt

Keep all consented input/receipts and pinned trusted source/model code in an offline prediction-only workspace. All three label files (consensus, rater A and rater B) must be physically inaccessible to the predictor, not merely unused by convention. Freeze all three hashes beforehand; no truth paths are passed to predictor. V2.2 rejects any explicit input reference to **any** of those three hashes; prediction binds all three digests, model, source and history receipts. Score verifies the consensus refs are exactly the two predeclared independent reviewer digests. Python cannot prove physical isolation or prevent malicious imported model code from accessing arbitrary paths; this is not a sandbox. A separately independent post-run execution reviewer must verify physical label isolation in the offline prediction workspace and file-access provenance.

Example, with actual reviewed digests substituted:

```bash
python -B tft-progress/local_hud_benchmark_v22.py predict \
  --base /path/to/reviewer-approved-local-root \
  --source-manifest source.json --source-sha256 SOURCE_HASH \
  --model-manifest model.json --model-sha256 MODEL_LOCK_HASH \
  --truth-sha256 CONSENSUS_HASH --rater1-sha256 RATER_A_HASH --rater2-sha256 RATER_B_HASH \
  --repeat 5 --threads 1 \
  --out /path/to/reviewer-approved-local-root/private-predictions.json
```

After sealing the prediction bundle, make the frozen label files available only to the separate scoring worker:

```bash
python -B tft-progress/local_hud_benchmark_v22.py score \
  --base /path/to/reviewer-approved-local-root \
  --source-manifest source.json --source-sha256 SOURCE_HASH \
  --model-manifest model.json --model-sha256 MODEL_LOCK_HASH \
  --truth-manifest truth.json --truth-sha256 CONSENSUS_HASH \
  --prediction private-predictions.json --prediction-sha256 PREDICTION_HASH \
  --timing-review timing-review.json --timing-review-sha256 EXECUTION_REVIEW_HASH \
  --out /path/to/reviewer-approved-local-root/aggregate-report.json
```

The independent execution/timing review retains V2's exact source/model/prediction bundle/timing-trace pins and actual CPU/full-attempted-field scope flags, plus `three_truth_digests_isolated_independently_verified: true`, the exact `truth_manifest_sha256`, `rater1_sha256`, `rater2_sha256`, and `truth_isolation_evidence` exact local evidence document ref. The receipt must describe actual isolated worker evidence, not a blanket trust flag. A scope/digest mismatch fails. Missing physical-isolation review fails qualification. The score report records the review and isolation proof hashes, and the standalone V2.2 checker requires the independent physical isolation attestation and exact same execution-review binding. Never transfer raw source or private prediction rows/truth to public artifacts.

## 5. Evidence and tests

Run:

```bash
cd tft-progress
python -B -m unittest test_hud_benchmark_contract_v1 test_local_hud_benchmark_v22 test_evaluate_gate_v22 test_evaluate_gate_v2 test_evaluate_gate_v21
```

81 generated tests passed in an isolated checkout-shaped directory with only the V2.2 release files and exact existing GitHub-main V2/V2.1 gate and fixture dependencies (48 runner V2.2, 8 standalone gate V2.2, 4 immutable helper tests, 21 prior gate). The locally pinned historical dependency was also available for all 125 tests (those 81 plus 27 runner V2 and 17 runner V1). Includes separate CLI prediction with all three truth files physically removed, exact source/model/ledger and per-role exposure binding, truthful overlap and unknown counts, unrelated/synthetic zero history provenance, ancestry splitting, rater input alias and pin replacement, equal value with wrong ROI, unresolved reviewed location, reviewer-box disagreement, hidden reason disagreement, explicit missing/mismatched physical isolation provenance, earlier-schema gate rejection and previous local security regressions. All inputs were fabricated test fixtures, never actual match footage. The runner is ready for authorized independent recordings only after the reviewer establishes model history, source ancestry, rights, and true PTS. No new classifier variants or actual qualification.

### Reproducible dependency pin and historical compatibility

The local V1/V2 manifests originally pinned `tft-vnext-train/modern-hud-qa/code/audit_contract.py` at SHA-256 4c48d85e960bf005c36b705795bc1d802092406182986a2a78cb7d14076ac7fb (5991 bytes). Repository main now has a different, newer independently edited file: Git blob 96daa2c0a0986974272440910926fbfdafe85f75, SHA-256 c6709c3e68a9cb919fcbd7b58b6dca27c789a6102c750270112579312c7d2e7a (6561 bytes). Its additions strengthen cross-partition source-duplicate checks, reviewer/source partition alignment and integer denominator checks in its own full QA evaluator. This is not a newline mismatch; preserve the user's newer original file. The five scalar/geometry functions actually needed by the local runner were byte-identical in both editions.

V2.2 now owns a separate immutable 885-byte helper-only dependency `hud_benchmark_contract_v1.py` (SHA-256 f299f15c27b053c957e444ad6a954094828f053d56ea811423cc83f74cf1388e); its five primitives are verbatim identical to both full editions. The runner directly verifies the helper source bytes against its in-code pin and compiles those exact bytes, never imports historical QA path or stale bytecode. The full QA evaluator is neither altered nor duplicated. The updated V2.2 source was tested in an isolated directory where the historical file does not exist; a one-line mutation of the adapter was also verified to fail import. Historical V1/V2 manifests are immutable: exact historical replay needs the original pinned local QA edition, not current main. Their helper behavior is identical in the newer file, but the full-file pin difference prevents a claim of exact historical dependency reproduction from current main.
