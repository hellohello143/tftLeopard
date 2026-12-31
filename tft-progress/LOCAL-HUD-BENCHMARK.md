# Local frozen HUD benchmark runner

This runner is ready for local **rights-cleared native recording frames** once genuine evidence is supplied. It does not start the locked 1,000-image acquisition and does not download, extract, transcode, train or inspect public stream audio. No actual rights-cleared recording has been supplied/tested here. The verified tests use two fabricated RGB images, a dummy deterministic predictor, and separate fabricated reviewer documents. Neither fixture nor static preview can qualify. The earlier static-preview replays stay separate.

## Files and trust boundary

All paths inside the caller-approved local `--base` directory are relative references `{"file":"subdir/name.ext","sha256":"<exact lowercase SHA-256>"}`. Absolute references, traversal, escaping symlinks, wrong byte hashes, duplicate frame bytes, duplicate decoded RGB pixels and repeated source recording rational timestamps are refused. Output is exclusive-create mode 0600 under that root. The tool hashes supplied recordings, not their audio. It does **not** authenticate the truth of a supplied consent, patch, creator/match identity, native extraction or PTS review; those facts require an independent real reviewer and pinned supporting records. The caller must run only trusted local model code in an offline worker. This runner is not a Python sandbox and cannot prove all dependencies of imported code by itself.

### Source manifest and supporting records

Everything uses schema `leopard-local-hud-benchmark/1`. Source manifest fields: `schema`, `source_scope` equal to `real_heldout_native_authorized_recordings`, exact references `rights_ledger`, `selection_plan`, `split_exposure_audit` and `frames` array ordered by the pre-frozen selection. A generated test can use `generated_fixture_not_qualification`, which never qualifies.

Rights ledger has `schema`, `assets` rows with `asset` original recording ref, `kind: authorized_local_recording`, `private_evaluation_permitted: true`, `reviewed_permission: true`, and exact local `permission_evidence` reference. No raw media redistribution follows from private evaluation permission.

Each frame requires `raster` exact local still reference, `decoded_rgb_sha256` SHA-256 of its RGB pixel byte buffer, `native_size: [width,height]`, `native_dimensions_verified: true`, `asset_sha256` in the rights ledger, original integer `pts` and positive rational `time_base: [numerator,denominator]`, `source_frame_pts_verified: true`, exact `timestamp_evidence` ref, private pseudonymous `match_id`, `creator_player_group`, `capture_session`, actual evidenced `patch`, `layout`, and one primary `primary_scene` from planning/combat/scout/choice_or_overlay/transition_or_occlusion. A filename, VOD date or image index is not a timestamp. Supply independently verified extraction linkage.

Selection plan has `schema`, `locked_before_predictions: true`, exact `ordered_source_sha256` list, separately reviewed flags `source_selection_and_metric_frozen_before_predictions` and `representative_visibility_strata_verified`. Exposure audit has `schema`, `reviewer_verified: true`, verified flags/counts of V2.1, including match, creator/player, capture/session, prior training/calibration/dev exposure, duplicate screening, patch/layout, rights, unresolved evidence and concentration. The existing gate module documents the complete required flags. No missing source ancestry is treated as cleared.

### Model lock

`model.json`: `schema`, `frozen_before_predictions: true`, `trusted_local_offline_entrypoint: true`, `reviewed_dependency_pins: true`, nonempty `code_files` and `artifact_files` arrays of exact local references (all required source, configs, profiles, OCR weights, lookup artifacts), `entrypoint` identical to one code ref, `configure_function` optional local no-argument symbol or null, and `predict_function` local symbol accepting a decoded PIL RGB image. Existing native/640 frozen research models follow configure/predict API; select a single exact model policy (or a separately pinned source-resolution router) before prediction. No other model selected mid-run. A result has `status: research_candidate_only` or `unsupported_viewport` (latter only with all values withheld), null `game_state` and exact three `fields` objects with typed `value`, source `roi` or null, and `attempts` list. A positive field without a valid source ROI is rejected.

### Dual source-only review manifest

Before any predictor is called, freeze two independent review files and consensus. Each has `schema`, exact `source_manifest_sha256`, a distinct private `reviewer_id`, `reviewed_before_predictions: true`, and one row per source per core field: `source_sha256`, `field` from phase.round_raw/lobby.level/economy.gold, `status: readable|hidden|unknown`, `value` (exact typed visible value, null otherwise), `bbox: [x0,y0,x1,y1]` for readable or null otherwise. Consensus references the exact `rater1` and `rater2` review files. Identical independent status/value must be preserved; disagreements are explicitly unknown, not reconstructed by the runner. This narrow version does not silently adjudicate a third reviewer. The truth manifest hash is passed to prediction, not its path or contents.

## Execute

Run from the repository root with a local prepared package, replacing every placeholder. No download occurs.

```bash
python -B tft-progress/local_hud_benchmark.py predict \
  --base /path/to/reviewer-approved-local-root \
  --source-manifest source.json --source-sha256 SOURCE_HASH \
  --model-manifest model.json --model-sha256 MODEL_LOCK_HASH \
  --truth-sha256 PRE_FROZEN_TRUTH_HASH --repeat 5 --threads 1 \
  --out /path/to/reviewer-approved-local-root/private-predictions.json
```

The predictor verifies all source/model pins before and after, warm-starts once, then runs the same full policy on each distinct frame the same number of times, alternating source order. It measures decoded RGB to full structured response (no disk decode), preserves unsupported viewport withholding, verifies repeated output equality, and privately records per-frame timing/field/ROI evidence. Actual CPU threading/device and full pipeline scope remain independently reviewable; requested thread count is not proof. The CLI returns its exact private bundle digest.

```bash
python -B tft-progress/local_hud_benchmark.py score \
  --base /path/to/reviewer-approved-local-root \
  --source-manifest source.json --source-sha256 SOURCE_HASH \
  --model-manifest model.json --model-sha256 MODEL_LOCK_HASH \
  --truth-manifest truth.json --truth-sha256 PRE_FROZEN_TRUTH_HASH \
  --prediction private-predictions.json --prediction-sha256 PREDICTION_HASH \
  --out /path/to/reviewer-approved-local-root/aggregate-report.json
```

By default score retains unverified timing flags (and so cannot qualify). Optional `--timing-review timing-review.json --timing-review-sha256 EXACT_REVIEW_HASH` is a separately pinned, independently reviewed post-run document. It has schema, exact prediction bundle, timing trace, source manifest and model lock SHA pins, distinct reviewer identity, `independent_review: true`, `device: cpu`, positive `actual_cpu_threads`, exact `timing_provenance_evidence` ref, and reviewed true assertions `full_frame_scene_layout_ocr_fusion_timed`, `all_attempted_fields_included`, `same_model_scope_verified`, `balanced_trace_verified`. Even a properly formed timing review does not establish actual source identity or rights. Score emits only anonymous aggregates and readiness; no raw pixels, per-frame identity/hash, literal prediction/truth values, or model weights. Treat reports as private until reviewed for release. Actual V2.1 readiness remains strict ≥95% readable correctness including abstentions, ≤100ms warm p95, zero hidden false emits, explicit unknown, and audited independent source/recording/selection/timing evidence.

## Verification

```bash
cd tft-progress
python -B -m unittest test_local_hud_benchmark test_evaluate_gate_v2 test_evaluate_gate_v21
```

38 generated tests passed (17 runner; 21 gate). Truth files were physically absent during generated prediction and restored only for score; corrupt source/model, duplicate byte/pixel/time, invalid rights/PTS/viewport, static scope, reviewer disagreement, invalid/missing timing repeats, cross-scope timing review, and unsafe local paths are rejected. A generated timing attestation never qualifies. Existing strict source ROI/value contract reused from `tft-vnext-train/modern-hud-qa/code/audit_contract.py` (SHA 4c48d85e960bf005c36b705795bc1d802092406182986a2a78cb7d14076ac7fb); V2/V2.1 gate modules required. This is an engineering fixture pass, not real-world model accuracy, benchmark gate approval or a claim all model dependencies have been independently audited.
