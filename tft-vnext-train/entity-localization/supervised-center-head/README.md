# Optional native stride-8 center/offset/size detector prototype

This is an additive class-agnostic supervised architecture, **not a trained TFT detector**. Prior diagnostics found candidate-center placement to be a serious heuristic limitation, but no target-cell collisions at stride8 among selected old body refs. That provides a future architecture hypothesis, not an accuracy prediction. Existing v2 Faster R-CNN and optional compact anchor ablation stay unchanged.

## Architecture and geometry

Native RGB raster is zero-padded to multiples of16 (never resized). Lightweight GroupNorm/SiLU convolutional stages at strides2/4/8/16; fuse projected stride8 features, downsampled stride4 detail and bilinear upsampled stride16 context at stride8. Outputs 1 class-agnostic center logit, 2 sigmoid fractional center-offset logits, 2 log-width/log-height values per cell. No semantic class, owner, holder or board position. Training uses focal-style weighted center BCE and smooth-L1 regression at occupied target cells; padded cells excluded from center loss. Reviewed zero-body frames contribute only center negatives. A strict preflight refuses any multiple reviewed bodies in one stride8 cell before writing model artifacts; no silent overwrite or arbitrary body removal. This is intentionally a one-slot prototype, not a solution for collision-heavy crowded footage. Half-open source boxes are decoded through bounded local-max candidates and clipped to exact source raster. No output is a confirmed gameplay entity.

## Training safeguards

The additive CLI imports the same original v2 prepare, admission and metrics pipeline. Verify dependency pins with sha256sum -c DEPENDENCIES.lock. Existing source rights review, creator/match/duplicate group separation, exact image hashes, split receipt pin, full reviewed coverage and genuine verified negatives are still required, and unresolved/ignored regions refused by the underlying sealed loader. No third-party source data are included. Real evaluation calibration/locked splits cannot include generated examples. The train split is checked for native side limit and stride8 cell collisions before training begins. No external/pretrained initialization accepted.

Model metadata independently pins head descriptor, descriptor digest (including source-code hash), checkpoint bytes and split/receipt digests. Loading is strict state dict only. Distinct calibration/locked receipts pin architecture digest and old digest constraints. No valid real calibration threshold preserves the lock; unknown scene returns no candidates; explicitly verified board scene plus matching metadata/calibration requires consent for CLI private output. Raw candidate scores are not probabilities. All resulting candidates are explicitly unreviewed, with unknown occupancy and null identity/owner/cell.

Future authorized usage:

    python detector.py train private-splits/train.json private-splits/receipt.json private-images models/center8 --receipt-sha256 "$RECEIPT_SHA" --max-source-side 1280

Calibrate only on the independent calibration split, seal threshold before any locked test, avoid model selection/posthoc tuning on locked results. Compare against both original and compact anchor profiles on authorized native source groups with predeclared budget, multiple seeds, exhaustive geometry metrics, small/crowded/bench coverage, calibrated abstention and real end-to-end latency. A stride4 or multi-slot alternative requires genuine collision pressure evidence; this prototype deliberately fails closed on ambiguity.

## Actual generated-only software smoke and resource diagnostic

    python -m unittest -v test_center
    python smoke.py private/generated-smoke
    python resource.py

Five tests passed covering collision rejection, exact padding and target-to-decoder geometry (within 1 px integer rounding), finite positive and negative backward passes, metadata tamper and external checkpoint refusal. Six completely original synthetic tiny fixtures ran actual CPU optimizer step, checkpoint save/strict reload, sealed calibration, locked software smoke and raw candidate path. This does not establish game quality. Synthetic metrics are deliberately withheld as performance claims.

One generated zero tensor 640×360, fresh random models, one CPU thread, two warmup and three timed candidate-path calls:

| Architecture | Parameters | Actual padded input H×W | Raw head output bytes | Median generated candidate path ms |
|---|---:|---|---:|---:|
| Center stride8 | 94,645 | 368×640 | 73,600 | 18.654 |
| Original MobileNet FPN anchors | 18,954,629 | 640×1152 | 486,000 | 410.953 |
| Compact MobileNet FPN anchors | 18,946,919 | 640×1152 | 291,600 | 460.773 |

These numbers are a resource diagnostic on different untrained architectures and resolutions, **not a like-for-like real-world detector benchmark**: center uses native pad-only resolution and local-max decoding, while anchors upscale and run RPN/ROI proposal selection. Anchor raw head counts exclude ROI outputs and anchor coordinates; all memory counts exclude activation and actual peak memory. Timing includes tensor preprocessing, forward and candidate postprocess but omits file decode/hash, OCR, identity and other full pipeline costs. Only three measured calls per arm; no p95 claim. The much smaller center model may have much lower representational capacity or fail under real domain complexity. No accuracy, real speed or superior model claim.

Pinned Torch 2.6.0 CPU / TorchVision 0.21.0 CPU. Source-safe package includes code, generated fixtures as source generator, tests and generated software/resource summaries only; private fixture files/checkpoints/predictions and all actual sources are excluded.
