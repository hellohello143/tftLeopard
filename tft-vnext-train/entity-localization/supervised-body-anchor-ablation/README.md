# Optional compact anchor supervised ablation (no default change)

Additive local detector CLI based on the existing v2 source-sealed trainer. The existing v2 files, dependencies, checkpoints and default model remain unchanged. Both profiles are fixed ahead of genuine supervised evaluation. The compact profile is a geometry hypothesis from the previous partial diagnostic audit, not a measured accuracy improvement.

- original: sizes 32,64,128,256,512 on each stride32/32/64 FPN level, ratios .5,1,2; 15 anchors per spatial location.
- compact_level_half_octave: size lists 16,23,32 / 32,45,64 / 64,91,128; same ratios; 9 anchors per spatial location.

Default for this optional CLI is original. Both are fresh random initialization only: no pretrained URL, old checkpoint, or external initialization (including correctly hashed files). The same seed gives exactly identical original v2 parameters and predictions on a generated test tensor; across profiles all shared initialized parameters are identical, including fresh RPN shared convolution. The incompatible compact classifier and box-delta outputs are separately randomly initialized. Profile descriptor/anchor head shape/SHA-256 are stored in distinct-version model metadata; load checks metadata, exact checkpoint bytes, profile and output head tensor shapes before strict loading. Calibration and locked evaluation receipt formats are distinct from v2 and explicitly pin the profile hash as well as the previous model/source/partition digest fields. Existing v2 metadata cannot be silently treated as this new experiment.

## Future authorized workflow

Use the existing v2 data admission, independent body review and split sealer without changes. This CLI imports its original prepare and metrics modules. Verify the exact sibling dependency hashes with sha256sum -c DEPENDENCIES.lock. Do not pass incomplete/ignored regions into the ordinary TorchVision training backend, or mix generated images into actual held-out real evaluation. No real data are included.

For the actual paired experiment, seal source-independent splits first. Predeclare fixed seeds, image resize, optimization steps, batch size, proposal capacity, hardware and stopping condition. Train the two profiles into separate fresh output folders. Example below assumes the existing v2 sealer created private-splits and that RECEIPT_SHA is the exact pinned file digest.

    python detector.py train private-splits/train.json private-splits/receipt.json private-images models/original --anchor-profile original --receipt-sha256 "$RECEIPT_SHA"
    python detector.py train private-splits/train.json private-splits/receipt.json private-images models/compact --anchor-profile compact_level_half_octave --receipt-sha256 "$RECEIPT_SHA"

Run calibration independently per model using its metadata SHA and never use locked test to choose tuning or threshold. Check the CLI help for the unchanged arguments and the new explicit profile. Existing generated-only smoke exception, real no-valid-threshold locked gate, source-byte validation, sealed data receipt and private candidate-output consent gates are retained. Only actual measured representative real evaluation could justify adopting the optional profile. Evaluate geometric precision/recall, bench and crowding/scale slices, independent held-out performance and end-to-end latency.

## Tested here

    python -m unittest -v test_profiles
    python smoke.py private/generated-original --profile original
    python smoke.py private/generated-compact --profile compact_level_half_octave
    python verify_smoke.py private

Run smoke only with fresh output folders; actual CPU forward/backprop/AdamW optimizer step, save, strict reload, calibration, locked evaluation and raw candidate path completed for **both** arms, each using six fully original synthetic tiny fixtures and one optimizer step. Unknown scene withheld candidates. Five unit tests passed: frozen descriptor agreement, compact shape, exact seeded v2 baseline state/prediction parity, shared initialization and external checkpoint refusal/profile tamper. Additional artifact check rejected crossed calibration receipts and a correctly hashed baseline checkpoint intentionally placed under compact metadata for head-shape mismatch. The private generated checkpoints, fixture images and detailed metrics are not published; source-only smoke reports intentionally omit synthetic accuracy as a performance claim.

Pinned Torch 2.6.0 CPU / TorchVision 0.21.0 CPU. No gameplay learning, newly obtained real rights, verified real quality or deployment. Nothing in this package grants training rights or changes the existing profile default.
