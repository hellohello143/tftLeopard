# Local frozen HUD benchmark runner V2

V2 is a focused security/reproducibility revision of the verified V1 runner. V1 and its exact manifest remain unchanged. V2 intentionally changes the input schema to `leopard-local-hud-benchmark/2`; do not silently reinterpret prior V1 input attestations as V2. See [LOCAL-HUD-BENCHMARK.md](LOCAL-HUD-BENCHMARK.md) for the base workflow, outcome vocabulary, source/model/truth manifest shape and qualification scope. Apply these changes before preparing a new V2 input package.

## Reviewed source receipts and exact inventory binding

All file references remain explicit local relative paths and lowercase SHA-256, and must resolve beneath the approved root. JSON duplicate members and non-finite constants are rejected.

- The rights-ledger row's `permission_evidence` now points to a structured local review receipt with `schema`, `asset_sha256` equal to the exact original recording SHA, `private_evaluation_permitted: true`, `reviewed_permission: true`, nonempty `reviewer_id`, and `evidence_document` explicit local ref. The underlying document can be a reviewed permission statement or record. The runner verifies bytes and binding, not the legal authenticity of the statement.
- Each frame's `timestamp_evidence` now points to a structured exact local receipt with schema, `source_frame` object consisting of the frame's `raster`, `decoded_rgb_sha256`, `native_size`, `asset_sha256`, `pts`, and `time_base` fields, plus verified native-dimension/PTS booleans, reviewer ID and exact local `evidence_document` reference. It must match the frame's metadata exactly. A receipt never substitutes for independently verified extraction from a permitted original recording.
- Both selection and exposure audit include nonempty `reviewer_id` and the same `source_inventory_sha256`: SHA-256 of the canonical compact sorted-key JSON encoding of `{"source_scope": source_scope, "rights_ledger": rights_ref, "frames": full_ordered_frame_array}`. Compute with the runner's `inventory_digest(source_manifest)` after completing frame and rights receipts. The explicit source selection list must also match frame order. This non-circular pin binds even patch, PTS, creator/match/session ancestry and layout metadata, not merely the image byte hashes. Every receipt change requires a fresh independently frozen selection/exposure attestation.

## Trusted source loader and runtime lock

The model lock still pins all required files, explicit entry point and configure/predict API. `code_files` must now contain Python source files; data, configuration, model weights and other binary artifacts go in `artifact_files`. A `runtime_versions` object includes exact Python version and a map of installed distribution names/versions, including Pillow and all actual model runtime dependencies (for example numpy, scipy, onnxruntime where applicable). Verify your actual frozen runtime rather than copying illustration numbers. No package installation or network use occurs in this runner.

The trusted pinned entry and Python dependencies imported under the approved root are compiled directly from verified source bytes, avoiding stale timestamp-based bytecode. An unpinned local import is rejected, as is a previously imported pinned model module. Import state is cleaned up on completion. Execute in a fresh dedicated offline process with only trusted reviewer-approved Python; this is not a Python sandbox, cannot prevent malicious trusted code from reading arbitrary files or downloading, and package version checks do not authenticate native binaries or every possible extension. Keep the truth manifest and both rater files physically outside the prediction worker's readable area until after the prediction bundle is sealed. V2 also refuses any prediction input reference with the frozen truth manifest digest. Never place review files in model dependencies, source receipts, or model-readable context.

Exclusive output is under the explicitly approved root; direct/ancestor symlink outputs are refused, final create uses no-follow where available, serializes a valid JSON payload first, and writes/fsyncs a private mode-0600 file without overwriting. The root is assumed to be a trusted local workspace, not a sandbox against a concurrent malicious filesystem mutator.

## Verified operator commands

Use V2 paths and the V2 source/model/selection/rights/timestamp/truth manifests. From the repository root, with all placeholder hashes replaced by actual reviewed frozen values:

```bash
python -B tft-progress/local_hud_benchmark_v2.py predict \
  --base /path/to/reviewer-approved-local-root \
  --source-manifest source.json --source-sha256 SOURCE_HASH \
  --model-manifest model.json --model-sha256 MODEL_LOCK_HASH \
  --truth-sha256 PRE_FROZEN_TRUTH_HASH --repeat 5 --threads 1 \
  --out /path/to/reviewer-approved-local-root/private-predictions.json
```

Only after prediction is sealed, restore the pinned truth files to the review worker and run:

```bash
python -B tft-progress/local_hud_benchmark_v2.py score \
  --base /path/to/reviewer-approved-local-root \
  --source-manifest source.json --source-sha256 SOURCE_HASH \
  --model-manifest model.json --model-sha256 MODEL_LOCK_HASH \
  --truth-manifest truth.json --truth-sha256 PRE_FROZEN_TRUTH_HASH \
  --prediction private-predictions.json --prediction-sha256 PREDICTION_HASH \
  --out /path/to/reviewer-approved-local-root/aggregate-report.json
```

A separate independently pinned timing reviewer remains required to certify actual CPU device/thread count, full attempted-field scope and balanced latency. Add the V1-documented `--timing-review` and `--timing-review-sha256` only when that review is genuinely available. Qualification thresholds are unchanged; genuine source recordings and independent source review are still absent.

## Verification

```bash
cd tft-progress
python -B -m unittest test_local_hud_benchmark_v2 test_local_hud_benchmark test_evaluate_gate_v2 test_evaluate_gate_v21
```

65 tests passed: 27 V2 runner tests, 17 previous V1 runner tests, 21 gate tests. The documented CLI sequence was executed in separate child processes against generated local RGB/dummy model only, with consensus and both reviewer files physically absent during prediction, restored only for score. Additional regressions proved V2 rejects cross-inventory exposure/selection, unrelated permission/PTS receipts, unpinned Python imports, stale timestamp pyc, ambiguous JSON, runtime mismatch, a frozen truth hash listed as a model artifact, symlink outputs, and malformed output before create. No real footage or model score was claimed and no benchmark was qualified. V2 depends on the same existing strict source field/value/ROI contract and gate V2/V2.1. No private inputs or model weights are included.
