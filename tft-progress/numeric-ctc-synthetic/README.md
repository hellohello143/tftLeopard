# Short literal numeric CTC head: rejected synthetic ablation

**Generated-only, no game data or model promotion.** Existing glyph/template and ordered-slot OCR experiments already cover shape classifiers, gold specialists and tiny numeric slot MLPs. The previous sequence-ocr documentation explicitly states that its stage model does not independently recognize the exact hyphen. This experiment tests a distinct segmentation-free horizontal convolutional head with CTC blank and literal symbols, including repeated digits, hyphen, comma, slash, decimal point, and unknown-marker class. No forced legal grammar, no guessing a number from an unknown token. Original procedural text only, on system-installed licensed Latin fonts. Native-small dark-counter style is a generic source-independent exercise, not actual Set19 crop evidence.

## Fixed experiment

The 8,632-parameter CNN has 2D convolutions and horizontal temporal output after height pooling, followed by two context 1D convolutions. Train on 4,800 independently generated DejaVu/Liberation glyph crops with fixed seeds, 10 epochs and single CPU thread. Calibration 600 Open Sans generated crops, locked test 900 Noto generated crops; no font-family overlap, no weights or threshold chosen by locked test. Renderer varies native glyph height 4–11 px, horizontal squeeze, subpixel phase, dark gradient, outline, noise/blur and JPEG. Visible repeated-stage/digit forms and literal comma/hyphen; malformed punctuation, similar O/I/S/B, significant token truncation, blank and arbitrary object patterns separately represent unknown/rejected controls. Synthetic negatives do not establish actual false HUD rate.

Training completed in 20.662 seconds; fixed epoch mean CTC loss 12.968→2.621. Real model weights exist only as local private NPZ (hash and length in train.json), not released. A fixed generic PP-OCRv6 tiny two-view complete-token baseline uses .90 emitted-symbol mean and matching strict literal grammar; new head receives same two original crop magnifications with unconstrained CTC greedy decoding and exact whole-transcript path probability (minimum across the two matching parsed views). Separate generated calibration grid per field, and separate optional incremental head rescue calibration on generic-withheld calibration cases, require zero synthetic negative acceptances, >=.98 observed accepted precision, >=30 accepted, and at least two accepting font groups. None eligible => abstain. No model score interpreted as empirically calibrated real correctness; exact CTC marginal remains model-assigned sequence probability.

## Result: reject all head policies

Even threshold zero yielded **zero** complete agreeing valid values on all 600 generated calibration crops (408 readable and 192 negative); no eligible head or incremental threshold in any field. The separately predeclared 900 held-out generated test crops contained 600 readable and 300 negative. All readable abstentions remain misses.

| Held-out generated crop outcome | Generic tiny fixed two views | New head calibrated reject | Generic + incremental head |
|---|---:|---:|---:|
| Readable correct (of 600) | 412 | 0 | 412 |
| Readable wrong | 2 | 0 | 2 |
| Readable withheld | 186 | 600 | 186 |
| Negative falsely accepted (of 300) | 23 | 0 | 23 |
| Negative withheld | 277 | 300 | 277 |

Strict agreement also withheld all cases because the head never qualifies. No baseline change. The head's decoded crop p50/p95 1.521/1.904 ms versus generic 4.413/5.574 ms describes this failed candidate, not useful speed improvement; no full game frame processing.

Post-study raw-output explanation on already opened fixed generated calibration and locked test only, no new training or selection: every 1,200 calibration and 1,800 test local head traces contains an unknown-marker token; zero literal hyphen, zero strict grammar output, zero raw exact rendered positive literal. This is a recognition/optimization collapse, **not** a confidence threshold failure. It cannot be fixed by forcing grammar without inventing values. Generic held-out raw exact literal pair matches 454/600 visible; raw unthresholded complete same-grammar values 455/600 correct and 55/300 false negatives accepted. Fixed .90 two-view guard reduces negative false admissions to 23/300 at cost of visible coverage. Neither model provides real-world precision guarantee. Do not train again on this examined held-out generated set or promote any current threshold. A future distinct head would need improved representation/training curriculum and a genuinely new frozen generated-font split, followed by independent authorized recent source validation. Current model remains unchanged.

## Reproduce

Requires existing local PyTorch CPU 2.6.0 runtime and prior pinned tiny OCR ONNX runtime/weights and exact CTC marginal source. No installs or network. Run python -m unittest -q test_numeric for six deterministic/mock tests; python train.py creates local private synthetic head and training aggregate; python evaluate.py compares fixed calibration and generated held-out; python raw_diagnostic.py prints grouped raw token categories only. Fonts and licenses are local Debian font packages DejaVu, Liberation, Open Sans, Noto; exact font byte hashes recorded in train.json, source license references already in repository font-licenses. No font binaries, rendered images, raw per-crop predictions, private weight arrays, actual game data or test-driven threshold changes distributed.
