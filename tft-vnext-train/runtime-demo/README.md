# Experimental OCR runtime demo

Not a live game analyzer, training export, or production extractor. Small opt-in wrapper around already-frozen research readers. It adds no weights or large dependencies. It emits only typed candidate observations, never confirmed facts or agent decision-time inputs; four original generic font-rendered crops were generated for smoke tests.

## Safe generated demos

From this directory, with sibling model directories present:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python ocr_runtime.py demo
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python ocr_runtime.py --model pretrained demo
    python test_runtime.py

Sequence arm: tiny checkpoint for stage/level, plus tiny and wider gold model exact agreement for gold. This run: 3-2 and 10 accepted as candidates, 7 and 0 abstained. Pretrained arm: pinned local PP-OCRv6 Tiny ONNX (see sibling model-manifest.json and licenses); 3-2, 7, 10 accepted as candidates, zero abstained. These four synthetic examples are NOT accuracy benchmarks. Zero is a typed integer when accepted; an abstention is null.

The two arms are separate. Do not union accepted outputs or substitute one for failures without separate calibration. No credentials, remote inference or model downloads. Pretrained arm requires sibling ONNX weights and local CPU runtime dependencies and fails if absent. Sequence weights and inference code SHA256 verified against public-safe manifest. Pretrained weights validated against pinned provider manifest; local adapter/probe hashes recorded.

## Actual local input restrictions

    python ocr_runtime.py local --source <authorized-640x640-image> --profile <reviewed-profile.json> --registry <private-acquisition-registry.sqlite> --grant-id <existing-id>

No self-created grants: existing registry consulted read-only for an active real completed-game analyze_local grant matching the exact file hash and grant ID. A derived screenshot/crop does not automatically inherit a video grant; if image cannot be registered with a legitimately reviewed matching grant, local command is blocked. Rechecks grant and source/profile hashes after inference. No image or raw text strings retained. JSON contains typed candidates, hash path/provenance, rejection rationale and score type. Analysis permission is not publication permission.

Reviewed profile exact keys, illustrative shape only:

    {"source_sha256":"<exact source sha256>","layout":"legacy_square_640x640_reviewed","field":"economy.gold","roi_xyxy":[290,518,311,537],"visibility":"visible_region_reviewed"}

Reviewer must independently establish layout and region visibility, not field answer. Coordinates above merely illustrate the historical geometry. Status visible_region_reviewed invokes reader; occluded_reviewed and unknown abstain. No future match state, known field values, or benchmark visibility truth provided to the model. Still-image exercise; rejects arbitrary native-resolution or unreviewed layouts rather than blindly applying historical offsets.

## Existing offline vision pipeline integration

Do not modify production v0.1 yet. Trusted pipeline must first check grant, verify calibration and mapping hashes, decode authorized source using original integer PTS and rational timebase, establish stable POV, localize reviewed source ROI and mask/visibility at that instant, and verify historical legacy geometry (or abstain). Only then can it call optional experimental reader:

    from ocr_runtime import load_reader, observe, LAYOUT
    reader, model_metadata = load_reader("sequence")
    record = observe(
        crop_rgb, field, reader, model_metadata,
        source_sha=verified_video_sha256,
        roi=verified_source_pixel_xyxy,
        layout=LAYOUT,
        visibility=reviewed_frame_region_visibility,
        source_class="authorized_completed_local",
        profile_sha=verified_profile_sha256,
        grant_id=verified_active_grant_id,
        source_pts={"pts":original_stream_pts_int,"timebase":original_rational_timebase},
    )
    # write separate experimental_candidate JSONL, not confirmed gameplay facts.

Helper assumes trusted pipeline already checked rights/layout; standalone CLI performs its own. Keep original PTS/timebase and viewport transform separate from invented match time. Never expose retrospective candidates to causal agent features without separately audited availability contract. Production adoption needs independently labeled rights-cleared sealed new recordings, calibrated precision/coverage/false-visibility and current layout support, not historical development metrics. Live or causal operation is not authorized by this experiment.

## Validation

Five safe tests passed: typed zero, unknown-region abstention without calling reader, incompatible geometry/malformed type/NaN score rejection, real-source grant failure, weight artifact mismatch failure. Both generated demo arms completed. See synthetic-demo.json, synthetic-pretrained-demo.json and smoke-test.log. No production pipeline edits or weight changes.
