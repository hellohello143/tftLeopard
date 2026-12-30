# Trained sequence OCR — CPU demonstration

This is a research model, not a production OCR release. It trains genuine compact neural classifiers using only original procedural glyph renderings, generated with system-installed licensed fonts. No TFT screenshot, game font, third-party screenshot crop, pretrained model, game assets, VOD, or external service was used for training.

## What is in the package?
- `train_ocr.py`: deterministic seeded procedural generator and NumPy training code, using Adam and exact categorical cross-entropy.
- `stage-weights.npz`, `numeric-weights.npz`: real learned model arrays, saved without executable pickle objects.
- `stage-metrics.json`, `numeric-metrics.json`: sample counts/seeds, calibration, held-out Noto font family test, and threshold curve.
- `font_manifest.json`, `font-licenses/`: source filenames, checksums and local Debian copyright/licence notices. Font binaries are not included.
- `predictor.py`: pure legacy-ROI predictor taking PIL RGB crop and field, no image filename, truth, or visibility.
- `evaluate_frames.py`: source hash verification, prediction-only output followed by a separate join of archived human-read labels.
- `historical-predictions.json`, `historical-evaluation.json`: 36 frozen historical screenshot opportunities with provenance and SHA-256, no image pixels. All were previously examined in the team’s development diagnostics.
- `train.log`: actual generation/training trace.

## Design
The models take a narrow dark-panel counter crop and use two contrast-normalized anti-aliased/binary views, each 14×42, plus six native quality/geometric metrics. Two hidden ReLU layers (192 and 96) predict three ordered numeric slots (digits 0–9 or blank) and a valid-sequence head; the stage model requires two nonzero digits and an explicit stage class, the variable-length numeric model preserves zero and repeated/multiple digits. Stage outputs use the learned stage-format validator and fixed separator representation. Because this architecture does **not** independently recognize the exact hyphen glyph, separator inspection remains a future explicit character-CTC task; do not claim arbitrary punctuation recognition. Raw rejected or invalid predictions remain distinguishable from observed zero. Negative examples include blank, missing digit, non-numeric text and invalid punctuation.

The synthetic renderer varies font family, weight, glyph size, horizontal squeeze, local gradient, dark background, brightness, glow, blur, noise and JPEG quality. Fonts are freely licensed DejaVu, Liberation, Open Sans; completely held-out Noto Sans and Noto Serif from the Noto family are used only in final synthetic testing. Train, monitor, calibration and test use different random seeds; identical labels can occur because the underlying alphabet is deliberately finite. Held-out fonts are never used to select weights or fit temperatures. The synthetic negative process is limited; a real overlay or object on a game board may look nothing like it.

Fit softmax temperature on the synthetic calibration split and choose the first score threshold whose nominal unadjusted one-sided 95% binomial error interval on accepted calibration candidates is at most 4%, with at least 100 accepts. This is a surveyed threshold on synthetic data; it is not a formal multiple-testing-adjusted guarantee. The exact-string score is the product of selected slot probabilities, not a calibrated probability of real-world correctness. The held-out font test is untouched by this threshold choice. For production fit a separate calibration model on rights-cleared grouped real match data; use independent threshold-selection and locked test groups, retain manual-review fallback and patch-specific coverage gates.

## Reproduce
Python 3, NumPy, SciPy, Pillow, the four local font packages. No network. Training constrains NumPy/BLAS to two CPU threads.
```bash
python train_ocr.py --kind both --samples 38000 --epochs 28 --output ./retrained
```
The package predictor loads weights adjacent to its module. Move the model module to the output directory for alternate weights. Training uses float32; exact weight bytes are not assumed portable across libraries/CPU providers.

To score the frozen local historical diagnostic, use the private images already available to the root and truth manifest from the benchmark lane:
```bash
python evaluate_frames.py ../root-benchmark/prediction-inputs.json ../../tft-cloud-test/private ../root-benchmark/frozen-ground-truth.json
```
The evaluation never feeds truth or manual visibility to model inference. Pixel ROI SHA-256 refers to tightly packed RGB bytes, not a JPEG/PNG container hash. The predictor specifically assumes the original square-distorted 640×640 fixture and its manually supplied field boxes; the hard-coded aspect restore and border trims are inappropriate for other HUD layouts. It must be preceded by a reliable layout/POV/visibility localizer before deployment. Synthetic test metrics demonstrate recognition of generated glyphs and degradations; historical results illustrate domain gap only. No original screenshots/fonts are packaged.

## Alternative gates and experiments

The original broad models are kept unchanged even if later checkpoints perform better on development. Additional approaches must be compared on the identical frozen benchmark, not selected and declared final based on those 12 seen screenshots:

- `agreement_predictor.py` combines the broad neural result and the earlier independent Tesseract reader. Both must independently accept exactly the same field value. The Tesseract reader uses fixed margins and previous thresholds, with no fitting on the historical outcomes from this training run. Its agreement score is not a new confidence calibration.
- `strict_calibration.py` reuses only the original synthetic calibration data to select a more stringent nominal 1% accepted-error upper-bound threshold (the target specified in the prior research plan). It preserves the broad weights and previous 4% nominal gate/metrics. Its result is not a real-world guarantee.
- `tiny_variant.py` trains different checkpoints from fresh synthetic samples, using a 72% severe tiny-glyph profile and 28% original broad generator: native glyph height 5–12 px, stronger horizontal squeezing, uneven padding, gradients, blur, JPEG, varied glow and bright peripheral lines, procedural non-text visual objects and deliberate clipped negatives. The variant uses fresh separate train/monitor/calibration/test seeds and Noto only in test. Both frozen broad and tiny-heavy checkpoints are evaluated against the same fresh, independent mixed synthetic Noto test. The outputs do not overwrite the original broad weights. For a fixed agreement gate, `dual_model_predictor.py` requires matching accepted values from both checkpoints; both share preprocessing and training font families, so do not assume independent errors.
- `audit_synthetic.py` regenerates the identical first locked test, verifies the saved metric counts, and reports risk slices by the retained foreground crop height and sequence length. These crop-height slices include bounding-box padding; they are proxies for actual native glyph size.
- Historical evaluator flags `--agreement`, `--strict`, `--tiny`, `--dual-model` write distinct prediction and evaluator records. The same source hashes, 36 manually localized ROI boxes, and externally held label manifest are used.

**Initial broad training result (observed):** Stage Noto-family held-out synthetic: 4,086 correct accepted, 72 wrong numerical sequences, 4 false assertions on negatives, precision 98.17% (4,162 accepts), visible-correct coverage 97.77%. Numeric Noto-family held-out synthetic: 4,106 correct accepted, 86 wrong numerical sequences, 7 false assertions on negatives, precision 97.79% (4,199 accepts), visible-correct coverage 97.09%. In the 0–9 px synthetic retained-crop-height slice, precision dropped to 91.26% stage and 90.93% numeric, reinforcing that high-resolution synthetic averages are not representative at extreme low pixel density.

**Historical development broad checkpoint:** 26 correct of 32 visible fields (10/12 stage, 9/10 level, 7/10 gold), six wrong accepted, no visible abstentions. Four hidden fields were all independently abstained without using the manual visibility. This increases coverage over the released OCR but is unsafe as an automatic high-precision labeler. Fixed broad/Tesseract agreement instead yielded 15 correct, no wrong accepts and 17 visible abstentions, with four hidden abstentions. This is deliberately conservative and does not surpass the existing Tesseract-only development coverage. Both results are archived without changing thresholds retrospectively. Real video, automatic visibility and ROI localization, modern patches and other HUD styles remain unvalidated.

### Impact of targeted degradation training

A total of four independently saved MLP checkpoints (249,932 learned parameters each) were actually trained: stage/numeric broad (38,000 training examples each), and stage/numeric tiny-heavy (48,000 training examples each): **172,000 procedurally generated training observations**, excluding synthetic monitor/calibration/test samples. No game footage was used to train them.

The tiny-heavy data distribution was designed for low native glyph density and harder negative/occlusion cases rather than for the specific historical truth labels. Against a fresh independently seeded 6,000-example hard/mixed synthetic Noto-only test per field type:

|Model family|Broad precision/visible-correct coverage|Tiny-heavy precision/visible-correct coverage|Fixed broad + tiny agreement precision/coverage|
|---|---:|---:|---:|
|Stage|87.02% / 79.02%|96.37% / 84.68%|98.96% / 77.50%|
|Numeric|78.74% / 74.97%|96.50% / 75.46%|98.45% / 70.57%|

Stage false assertions on deliberately invalid/occluded synthetic examples fell from 87 to 5, numeric from 270 to 30. The test uses fresh seeds and an independent font family never used for model weight fitting; the exact valid string is the target. This is a measurable synthetic robustness gain, not modern TFT vision accuracy.

|Identical historic development set|Correct visible|Wrong accepts|Visible abstentions|Hidden false accepts|Hidden abstentions|
|---|---:|---:|---:|---:|---:|
|Broad MLP|26|6|0|0|4|
|Broad MLP + Tesseract agreement|15|0|17|0|4|
|Broad MLP, stricter 1% nominal synthetic gate|26|4|2|0|4|
|Tiny-heavy MLP|27|1|4|0|4|
|Broad + tiny-heavy MLP agreement|24|1|7|0|4|

The single shared incorrect broad/tiny agreement is a gold reading of 27 as 17: exact agreement between two models trained independently on different synthetic mixtures does not prevent correlated glyph errors. This is why neither confidence temperature nor multiple-model votes justify claiming measured real precision.

The exact-string calibration audit fits an isotonic correction on fresh synthetic examples, selects a threshold on a different fresh synthetic seed, then evaluates on the held-out Noto synthetic test. Ten-bin conditional ECE changed from 0.00871 to 0.00637 for stages and 0.01267 to 0.00717 for numeric. Stage Brier slightly worsened (0.00920→0.00966); numeric slightly improved (0.01356→0.01342). Raw slot probabilities and the calibrated exact-candidate score are both documented. Neither is a probability estimate for actual TFT video. See exact-string-calibration-audit.json.

Only ASCII decimal digits and the legacy hyphenated one-digit stage pattern are supported. This is neither multilingual general OCR nor a unit/item detection model. Real video validation must use rights-cleared sources, separately grouped game/match/patch/creator splits, true ROI/visibility evaluation, actual calibration on those sources, and a locked confirmatory test.

The corresponding stricter gate on the tiny-heavy models selected synthetic thresholds 0.71 (stage) and 0.82 (numeric), applying the same prespecified nominal 1% risk target. On the hard/mixed held-out Noto synthetic samples it yielded 99.29% stage and 99.35% numeric precision. On the frozen 32 visible historical development fields it produced **19 correct, 0 wrong, 13 abstentions** and 4/4 hidden abstentions. Zero wrong accepts on 19 related, previously examined opportunities does not establish the release precision target. This is one candidate for prospective human-reviewed evaluation; default thresholds and every experimental arm remain archived. Use strict-tiny-calibration.json, strict_tiny_predictor.py and evaluator --strict-tiny.

### Final gold-only specialist experiment

A fifth original trained checkpoint uses 52,000 freshly generated gold-oriented training samples (total 224,000 training observations across all five checkpoints). The wider 256/128-hidden-unit model emphasizes variable 1–3 digit strings, repeated digits and subpixel raster phase, with independent synthetic monitor/calibration/test seeds and Noto-only held-out fonts. No historical labels were used to construct or fit the model, choose the synthetic gate, or define the gold-only agreement rule. All historical checks are development-only.

|Synthetic held-out Noto test|Frozen tiny numeric precision/coverage|Gold-focused precision/coverage|Fixed tiny + gold agreement precision/coverage|
|---|---:|---:|---:|
|Gold-focused renderer, fresh seed|95.15% / 73.31%|96.58% / 79.46%|99.48% / 71.47%|
|Original mixed renderer, separate fresh seed|96.48% / 73.92%|95.29% / 72.26%|99.20% / 68.59%|

Gold-focused training improves its intended independent renderer but does not universally beat the previous numeric model on the original mixed renderer. Both checkpoints and negative outcomes are retained.

On the historic 36 fixed opportunities, hybrid gold-only specialist + tiny stage/level gives 28 correct, 1 wrong, 3 visible abstentions, and 4 hidden abstentions; gold alone is 9 correct/1 wrong across ten visible. The fixed equality gate already computed on the independent synthetic gold test, when used for gold alone and retaining tiny stage/level, gives **27 correct, 0 wrong, 5 visible abstentions, 4 hidden abstentions**: stage 11 correct/1 abstain; level 8 correct/2 abstain; gold 8 correct/2 abstain. Since these recordings have been seen repeatedly for development, these results justify only taking the candidate to a new blinded qualified evaluation, never deploying it as a certified high-precision annotator.

Gold files: gold_specialist.py, gold_predictor.py, gold_agreement_predictor.py, gold-variant/numeric-weights.npz, gold-variant/gold-metrics.json, gold-train.log. Trial APIs keep old stage/level models when field is not gold. The private evaluator flags --gold and --gold-agreement produce distinct evidence-bearing records. Public synthetic-safe manifest excludes all source-specific historical labels and prediction artifacts, as well as raw source images.
