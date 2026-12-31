# Actual supervised body detector training interface (ready for authorized captures)

This is a real train/calibrate/locked-evaluate/infer workflow using TorchVision Faster R-CNN MobileNetV3 Large FPN (18.95M parameters, two classes including background). It is **not yet a trained TFT detector**. CPU smoke performed one optimizer step on two original generated images; six tiny originals total exercised calibration, locked evaluation and source-bound inference. Exact same generated checkpoint reproduced in two runs. No real footage, proprietary pixels or uncertain-rights diagnostic labels trained on. No gameplay accuracy claim.

## Install
Python3.12, tested CPU torch2.6.0+cpu and torchvision0.21.0+cpu. Make an isolated environment:
```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-core.txt
```
The CPU package pairing is from [official PyTorch versions](https://docs.pytorch.org/get-started/previous-versions/). The two-class detector is built using the [TorchVision detection API](https://docs.pytorch.org/vision/0.21/models/faster_rcnn.html). No weights download by default; the code creates a random network. For meaningful training, one can supply a compatible local 91-class TorchVision detector state dictionary after reviewing its model/license/provenance, exact hash pinning and architecture compatibility; the class predictor is replaced with a visible-body region predictor. This optional initialization path was not tested with an actual external checkpoint. It deliberately does not invoke a provider downloader. Check all license terms before publishing a model; none is distributed here.

## Workflow
First obtain genuinely source-owner-authorized or explicitly licensed recordings and exhaustive source-local body labels using the sibling `body-training-contract`. A reviewer/data steward seals the datasets before trainer access:
```sh
python prepare.py reviewed-manifest.json private-source-root sealed --allow-private-output
```
The stewards retain locked labels independently. `prepare` checks exact source bytes, dimensions, source-group split leakage (creator or explicitly within-creator match-disjoint), duplicate risks, rights attestations, and coverage. **This backend refuses ANY ignore regions or unchecked source area** because TorchVision losses do not honor arbitrary COCO ignore masks. Use only exclusively exhaustive full-frame reviewed examples; unresolved occluded/ambiguous regions stay in the diagnostic dataset rather than being silently used as negatives. The steward produces separate split manifests and a digest receipt. Each following stage reads only the specific split it receives. Source rights attestation must be separately verified; the receipt is an integrity seal, not a legal approval or signature.

```sh
python detector.py train sealed/train.json sealed/receipt.json private-source-root private-model --epochs 20 --batch-size 2 --min-size 640 --max-size 1280 --device cpu
python detector.py calibrate sealed/calibration.json sealed/receipt.json private-source-root private-model calibration.json
python detector.py locked sealed/locked_test.json sealed/receipt.json private-source-root private-model locked-report.json --calibration calibration.json
python detector.py infer /path/to/local-image.png HASH private-model calibration.json --scene board_verified --allow-private-output
```
For a properly equipped CUDA environment install the matching official CUDA wheel pair and select `--device cuda`. Default geometry path preserves aspect ratio and rescales to min640/max1280, adjustable for small body boxes. The training command offers local pinned `--init-checkpoint`, `--init-sha`, and `--init-license` arguments. No external data is accessed. The trained model is saved as a tensor state dictionary and loaded with `weights_only=True`; exact hash checked. No overwritten checkpoints/reports. Training seeds/config/receipt are recorded; GPU bitwise reproducibility is not asserted.

Calibration selects one threshold over predeclared values on its own split only. Locked evaluation verifies the model, receipt and calibration digest before reading the exact locked split. Reports threshold TP/FP/FN, precision/recall/F1, mean matched IoU, AP50/AP75 (101-point interpolated ranked AP with configured detector cap/internal score minimum), exhaustive negative frames, per-scene metrics, bench/neutral/partial recall, and full warmed decode/hash/inference/JSON p50/p95. These are body geometry metrics only, not gameplay mastery. Actual sources and generated source counts are labeled separately. No model probability assertion. Unknown scene route abstains, not an empty inventory; caller-confirmed scene returns unreviewed source-local geometry candidates only, no identity/owner/deployed cell or world state.

`python smoke.py /new/private-smoke-dir` runs actual generated-only CPU training/calibration/locked metrics/inference. `python -m unittest test_pipeline.py` checks the split seal, rights/ignore guards, tamper handling, receipt binding, unknown scene and exact metric arithmetic. In this environment eleven generated contract tests and standalone candidate CLI also passed.

All model states, official dependency packages, private splits, per-source metrics/candidate rows and original source media excluded from the public package. Only code, environment pins and a generated-only aggregate are shared. No model promotion until genuine permissioned, source-separated benchmark validates accuracy and speed.
