# V2 contextual glyph ensemble
This is a separate, independently frozen model. It does not overwrite V1. It improves synthetic gold and isolated glyph performance, not historical screenshots. An independent length/visibility head helps reject partial-digit hypotheses such as 10 interpreted as 0.

## Changes
- Retain V1's trained LinearSVC as one ensemble input; add MLP (80,40 hidden units, ReLU) trained on 7,800 new isolated and 6,729 true context glyph features, total 14,529. For context glyphs, render original synthetic strings, carry one mask per character through the same resize/rotation raster, and extract a known char bounding region. Hard negatives include character lookalikes and punctuation.
- New multivariate glyph score calibrator fits linear model logits and log MLP probabilities on 3,380 independent Noto glyphs. New whole-field length/visibility logistic heads trained on 3,300 independent sequence images, no source ID inputs. Length 0 means synthetic unknown; length mismatch or strong unknown suppresses a candidate rather than adding or removing a digit.
- V2 uses the same frozen five-threshold segmentation and grammar, but joint score includes length probability. Field thresholds derive from a NEW 1,200-sample synthetic sequence calibration set (400 per field: 300 readable, 100 unknown); precision target >=98%, zero unknown assertions, at least 15 accepts. There are no historical training images or labels in the training/calibration path.
- Same heldout set as V1 byte-for-byte: 960 ordered source RGB images/labels hash 91079bf108495e4f0d32471b7f4736fc0933f255ed742f2a131f680a26274fe8, verified with verify_same_holdout.py. Heldout font family Open Sans.
- Training seeds: isolated 66121, line-context 44129, MLP 16512, isolated calibration 29311, length heads 90021+field-index, sequence calibration 88113+field-index, test 19477. Font notices copied from local packages; no font file or artwork distributed.
- 119.84 s local CPU model generation and evaluation. Installed sklearn 1.8 earlier failed on string-label early stopping; encoded labels fixed it. MLP reached max 50 iterations and score-calibration logistic reached configured iteration cap; warnings retained, no claim numerical optimum. Metric values are empirical synthetic results.

## Results (same synthetic heldout set)
| Field | V1 correct / visible | V2 correct / visible | V2 wrong visible | V2 hidden false |
|---|---:|---:|---:|---:|
| Stage | 72/240 | 22/240 | 2 | 0 |
| Level | 41/240 | 43/240 | 0 | 0 |
| Gold | 0/240 | 33/240 | 0 | 0 |

V2 isolated glyph accuracy 88.33% versus V1 86.35%. Gold now has nonzero synthetic coverage (13.75%) and 33/33 accepted correct in this finite generated test; Stage drops and accepted precision is only 22/24. V2 is **not** uniformly superior. Synthetic precision does not imply actual TFT precision. Both frozen V1 and V2 abstained on all 36 historical ROI inputs (32 legible, four hidden); no labels gained and precision undefined. This is a negative domain-transfer finding, not real game improvement.

## Use
Run train_v2.py from this folder after V1 weights exist. Safe numerical export:
```shell
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python train_v2.py
python export_portable.py
python verify_same_holdout.py
```
The independently checked portable_predict.predict_crop returns the same typed output/reason and score within 2e-5 as the trusted locally trained joblib model on 51 synthetic examples. It loads only numerical arrays (allow_pickle=False).
The historical predictor/scorer uses identical frozen ROI manifest and separate truth file:
```
python benchmark.py predict ../root-benchmark/prediction-inputs.json ../../tft-cloud-test/private historical-predictions.json
python benchmark.py score historical-predictions.json ../root-benchmark/frozen-ground-truth.json historical-scored.json
```
No gameplay screenshots are part of this artifact. The 12 historical screenshots are an oracle-region diagnostic, not video, independent new gameplay or automatically localized fields.
