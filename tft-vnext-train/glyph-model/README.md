# Independent tiny-glyph classifier, V1
A trained, **synthetic-only** HUD reader; lightweight CPU model, not a validated gameplay recognizer. V1 is frozen. V2 is a separately frozen variant in the sibling folder.

## Architecture
- Original generic characters 0–9 and hyphen, plus explicit reject class. Render with local licensed fonts at small native raster sizes; random aspect, rotation, subpixel position, glow, low contrast, textured backgrounds, blur, color cast and JPEG artifacts.
- Isolated 24x24 image, 754 feature dimensions (576 intensity, 128 unsigned HOG, 48 row and column projection and two geometry features). Independent 12-class LinearSVC and multinomial score calibrator. 
- Source crop is never enlarged into new evidence: bicubic only assists segmentation. Five threshold views propose actual glyph regions, with one explicit valley split for wide regions. Candidate text needs multiple threshold views and no close competing valid text. No missing hyphen/leading digit insertion; no dictionary forcing.
- Grammar: stage 1–9/1–9 with actual hyphen, level 1–10, gold 0–999. Distinguish integer zero and null. Unrecognized/ambiguous crops or unsupported values abstain. A raw score is not an empirical probability for actual gameplay.
- Thresholds chosen **before** any historical inference, on a separate synthetic sequence calibration split: maximize correct accepted, require at least 98% accepted precision, no accepted unknowns and >=15 accepted examples. If no threshold suffices (V1 gold), fail closed.

## Training and evaluation
- 13,000 isolated training glyphs (DejaVu and Liberation family), 2,990 isolated calibration glyphs (Noto), 2,990 isolated heldout glyphs (Open Sans). Whole-sequence calibration and heldout each 960 generated crops; each field has 240 visible and 80 hidden/invalid candidates.
- Synthetic heldout isolated glyph accuracy: 86.35%.
- Synthetic heldout stage: 72 correct / 240 visible, 1 wrong, 0 hidden false asserts, 30.42% visible coverage.
- Synthetic heldout level: 41 correct / 240 visible, 0 wrong, 0 hidden false asserts, 17.08% coverage.
- Synthetic heldout gold: 0 accepts, precision undefined. Gold raw classifier guesses had high-confidence errors; abstain-all is the honest response to failed calibration gate.
- Training + calibration + holdout 100.17 seconds on local CPU, one thread configured. No paid GPU, downloaded weights, real game training images, or tuning on historical labels.
- Font usage and file digests in font-manifest.json; package copyright notices in font-licenses. Original fonts are not redistributed.

## Use
From this directory:
```python
from PIL import Image
from portable_predict import predict_crop
result=predict_crop(Image.open("your_already_authorized_crop.png").convert("RGB"), "economy.gold")
# result["value"] is None or typed; no source ID, ground truth or visibility flag is input.
```
The safer portable NPZ export uses allow_pickle=False. The original joblib training artifact is included for reproducibility and should only be loaded when its own SHA256 is verified. The numeric and joblib routes matched typed values, reasons, and scores within 2e-5 on 51 independent synthetic examples.

```shell
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python train_glyphs.py
python export_portable.py
python benchmark.py predict ../root-benchmark/prediction-inputs.json ../../tft-cloud-test/private historical-predictions.json
python benchmark.py score historical-predictions.json ../root-benchmark/frozen-ground-truth.json historical-scored.json
```
Run the scorer separately only after writing blind predictions. Historical restricted stills are not copied into this model package. Exact pixel/source hashes and the 36-row prediction manifest establish provenance.

## Frozen historical result
Both V1 and V2 abstained on all 36 historical ROI opportunities (32 visible, 4 hidden). V1 has 0 correct, 0 wrong and 0 false hidden assertions; accepted precision is undefined. All source digests and exact ROI pixel digests were checked. The synthetic model therefore cannot replace the baseline or established OCR path on real footage.
