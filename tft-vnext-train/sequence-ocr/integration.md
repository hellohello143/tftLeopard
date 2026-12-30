# Integration contract (research only)

```python
from predictor import predict_crop
r = predict_crop(old_hud_roi_as_PIL_RGB, "phase.round_raw")
# r["value"] is "3-4" or None; never substitute 0 for None.
# "lobby.level" and "economy.gold" return an integer or None.
```

- All predictors require the fixed historical ROIs (already provided by the benchmark), including measured legacy square-distortion geometry. Native video integration must first localize field and POV, estimate actual sample/display aspect ratio, segment shop-hidden states, and pass layout-aware crop parameters. Do not blindly apply historical pixel offsets to other patches/platforms.
- predictor = two broad synthetic MLP weights; tiny_predictor = two independently trained tiny-heavy synthetic weights. strict_predictor uses baseline weights but different strictly synthetic thresholds; agreement_predictor gates broad predictions on frozen Tesseract heuristic consensus; dual_model_predictor gates broad/tiny model agreement. Every candidate path uses the same no-truth function signature. strict_tiny_predictor uses tiny weights with the same stricter synthetic target. None is a release default.
- Value is only populated after grammar/presence/threshold checks. raw_sequence is advisory, not authoritative. Preserve score type, rejection reason, outer ROI hash and tight-ROI hash. Raw score is never a calibrated real TFT probability. Where agreement rejects, both competing values and attempts are retained.
- Six alternative predictors are experiment arms. Do not union their accepted values to increase apparent accuracy on the seen historical frames. Select per-field operating points on a future authorized development set; certify one frozen model and calibrator on disjoint grouped real recordings. Keep auto-labeling opt-in or human-reviewed until precision/coverage target and hidden-field false-accept target pass.
- Stored model arrays are safe NumPy .npz numeric arrays loaded with allow_pickle=False, and contain no images or fonts. Runtime dependencies: Python/NumPy/SciPy/Pillow; Tesseract only for optional classical-reader gate. Training additionally requires local licensed fonts documented in manifest; the calibration audit requires sklearn.
- Output hashes use RGB pixel bytes. Independent benchmark joins truth only after recording predictions. Historical opportunities are all development, not real validation, and include four deliberately hidden fields. Synthetic assessments test generated text with disjoint seeds and Noto held-out fonts, not TFT footage.

Final experimental candidates include gold_predictor (wider model only for economy.gold, tiny checkpoints elsewhere) and gold_agreement_predictor (two independent synthetically trained gold models must both accept exactly the same value; tiny for stage/level). The latter recovered 27/32 correct and no wrong assertions on seen historical development frames, but correlated errors, future patches, dynamic layouts and real-score calibration remain untested. Do not make this a production default on that evidence.
