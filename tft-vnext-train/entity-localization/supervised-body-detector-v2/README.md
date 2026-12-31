# Supervised TFT body detector v2: local operator workflow

Actual training/calibration/evaluation code, but **not a trained TFT model**. The v2 hardening was tested on six original generated tiny images only: one CPU optimizer step, finite loss, verified state reload, sealed calibration and locked metric smoke, raw candidate path, unknown-scene and no-valid-calibration abstentions. No gameplay accuracy claim, real training or new synthetic model experiments.

## 1. Install privately
Python3.12, tested CPU torch2.6.0+cpu and torchvision0.21.0+cpu. See [official PyTorch versions](https://docs.pytorch.org/get-started/previous-versions/) and [Faster R-CNN API](https://docs.pytorch.org/vision/0.21/models/faster_rcnn.html).

    python -m venv .venv
    . .venv/bin/activate
    python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
    python -m pip install -r requirements-core.txt

GPU optional: install corresponding official CUDA wheel pair and verify CUDA works before choosing --device cuda. GPU not smoke-tested, no GPU speed claim. CPU dependencies and generated checkpoint stay private.

## 2. Intake and annotate
Use sibling body-training-contract-v2/README.md and intake.py with original authorized captures. Review underlying rights and private training scope, not merely ownership. Native source hash/dimensions and creator/recording/match/duplicate groups mandatory. Label all visible actor bodies, genuine verified empty controls, and unresolved/overlay ignores. Default creator-disjoint; explicit within-creator match disjoint only for one owner, with limited generalization claim. Each split needs both body positives and verified empty controls. Actual calibration/locked splits require authorized real sources only; generated smoke is separate. Two independent reviewers and adjudication for calibration/locked. Backend refuses ANY ignore mask or unchecked source area instead of silently using them as negatives.

## 3. Data steward seals the split
    python prepare.py reviewed-manifest.json private-images sealed --allow-private-output
    R=$(sha256sum sealed/receipt.json | cut -d' ' -f1)

Steward retains locked labels independently and sends expected receipt SHA separately to trainer; Windows PowerShell SHA equivalent is (Get-FileHash PATH -Algorithm SHA256).Hash.ToLower(). Do not recompute expected digests after untrusted edits. Receipt is integrity seal, not signature or permission grant; each later stage only receives its own split. Exclusive outputs, no silent overwrite.

## 4. Train
    python detector.py train sealed/train.json sealed/receipt.json private-images private-model --receipt-sha256 "$R" --epochs 20 --batch-size 2 --min-size 640 --max-size 1280 --device cpu
    M=$(sha256sum private-model/metadata.json | cut -d' ' -f1)

Random initialization by default, no automatic model downloads. Optional compatible local 91-class TorchVision detector initializer requires reviewed provenance/license and exact SHA with --init-checkpoint, --init-sha, --init-license; actual external-initializer path untested. For meaningful future real training, choose architecture/initializer using train/calibration only. Checkpoint loader bounds file and tensor payload, hashes exact bytes before deserialization, uses torch.load(weights_only=True,map_location='cpu'), rejects non-tensor states, and strictly loads expected architecture. No guarantee against all checkpoint attacks: only use trusted local and permissioned checkpoints. Source hash checked against same bounded bytes used for decoding. Seeds, model config, split SHA, threads and actual hardware recorded. No GPU deterministic claim.

## 5. Calibrate and evaluate locked once
    python detector.py calibrate sealed/calibration.json sealed/receipt.json private-images private-model calibration.json --model-metadata-sha256 "$M"
    C=$(sha256sum calibration.json | cut -d' ' -f1)
    python detector.py locked sealed/locked_test.json sealed/receipt.json private-images private-model locked-report.json --calibration calibration.json --model-metadata-sha256 "$M" --calibration-sha256 "$C"

Metadata/calibration pins come from trusted prior outputs. Threshold selected on calibration only. If no true detection on real calibration, locked test is blocked to preserve it; improve train/calibration first. Generated-only software smoke may explicitly evaluate a no-valid threshold. Reports exhaustive geometry TP/FP/FN, precision/recall/F1, AP50/AP75 (ranked cap/internal minimum), matched IoU, scene/bench/neutral/partial recall, verified negative false regions, and warmed full file/hash/decode/tensor/infer/postprocess/JSON p50/p95 with hardware, threads, batch and warmup. No semantic identity or gameplay state claim.

## 6. Candidate-only inference
    python detector.py infer private-images/game01/frame001.png SOURCE_SHA private-model calibration.json --scene board_verified --model-metadata-sha256 "$M" --calibration-sha256 "$C" --allow-private-output

Caller-confirmed exact source scene/hash only. Unknown scene or no valid calibrated threshold abstains without asserting empty inventory. Raw score is not calibrated probability; body boxes remain unreviewed and identity, owner, deployed cells and world state unknown.

## Verification
Nineteen generated regression tests plus actual tiny generated-only CPU software smoke. No real collection or training. Prior v1 remains immutable; v2 uses stricter schema/receipt. Source-only release includes code, dependency pins and generated aggregate, no model states, images, private labels, predictions or rights assertions. No production promotion or 1,000-image benchmark until authorized representative quality/speed is established.
