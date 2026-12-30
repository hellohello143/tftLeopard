# Experimental class-agnostic entity candidates (synthetic training only)

**Stage:** Executable experimental candidate detector; not a game-validated entity recognizer. This does not identify champions, determine real health, assign hexes, count inventory, or infer empty/unoccupied slots. It always emits unknown owner/zone/occupancy/entity kind and unreviewed evidence proposals; absence of a candidate is not absence of a unit.

## Pipeline

1. Original-size RGB color screening (green/red chromatic components), tiny horizontal morphological operation, connected-component stripe proposals.
2. Candidate features: visible stripe geometry, coverage/row-column regularity, luma/edges/saturation, six nearby regions and normalized position. 56 hand-engineered numeric inputs.
3. Baseline: select elongated, filled components by fixed shape thresholds and approximate a body below the marker using visible core width.
4. Learned small CPU model: 64-tree class-balanced ExtraTrees classifier judges marker proposals. Separate 64-tree regression forest estimates four body bounds relative to visible marker center/width. It is intentionally simple: the underlying full bar may be much wider than its filled core. A predicted body is an approximate region for review, not a measured body box.
5. Independently generated calibration seeds select a marker F1 operating point; real screenshots never affect training or threshold selection. Score approximates synthetic marker-likeness only, not trustworthy calibrated game-field probability. Numeric-only compressed weights store tree arrays, loaded using NumPy with allow_pickle=False. Export verified against original sklearn models numerically.

All generated visuals are our own abstract geometric patterns: no game art, skins, sprites, VOD footage, or published dataset images are used for training. Generator creates geometric bodies, empty tiles, colored marker and backing strips, saturated decorations and shape decoys; partial fill, JPEG compression, blur, color variation, dense arrangements, and an overlay in the shifted profile. These are deliberate assumptions, not empirical claims about Riot rendering. Units with unsupported colors, tiny/occluded badges, or no marker will often be missed. Synthetic true marker boxes are visible **filled segment** extents; challenge marks explicitly covered overlay stripes occluded. Because shapes are drawn in sequence, dense scenes may have additional partial overlaps; generated bodies describe the designed silhouette even where intersecting other objects. The synthetic criterion does not validate game visibility.

## Run

In this directory, with Python 3, NumPy, SciPy, Pillow, and scikit-learn for training (the exported detector requires only NumPy/SciPy/Pillow):

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python train.py
    python -m unittest -v test_localize
    python benchmark.py
    python predict_frame.py /path/to/authorized/recorded-frame.jpg

The last command emits candidate-only JSON in source-pixel half-open xyxy coordinates, with file hash, source raster dimensions, model method and score limitations. It does not write pixels or frames. Training emits weights.npz and training.json. The evaluation script uses sibling tft-cloud-test and tft-intelligence directories for the 12 already-available legacy-image diagnostics: these source image files are deliberately not bundled; when absent, those are missing evidence, not zero detections. No access to external recordings or network is required. The exact historical reference IDs, hashes, model outputs and confidence values are preserved in per_frame.jsonl. No image pixel arrays are included.

## Evaluation methodology

The generator's training seeds are 100000 onward, calibration 200000 onward. Separate 300000 onward IID synthetic held-out layouts and 400000 onward shifted challenge layouts evaluate the exact chosen operating point. Neither suite is used to tune the thresholds. Report body localization against the designed body box and marker localization against visible filled marker box, separately. Count score-ordered one-to-one hits at IoU thresholds 0.25, 0.50, 0.75. Scores on each benchmark are *point estimates* with no claim of confidence bounds or independent real-match support.

The 12 historical RF100 screenshot references are verified SHA-256 byte-for-byte against the release manifest, and source-scale normalized YOLO body box annotations are converted to native encoded pixel coordinates. The six previously used project diagnostics and six previously unused diagnostics are reported separately and combined. Neither is a truly independent modern match test: patch and match IDs are unknown. No historical bar labels exist, so those screenshots can only test approximate body boxes, not marker detection accuracy; false positives are unmatched against available reference labels and may include legitimate units/markers that the upstream classes do not label. Do not use their labels as complete-negative truth. Background and body geometry differ markedly from toy patterns, so expect domain shift even if synthetic metrics are strong.

## Release gate

No canonical ontology row created. To advance, obtain permission for real model-training footage and disjoint full-game evaluation, label marker vs body separately (including absent/occluded markers), use native source video, verify patch/layout/phase, and validate box precision, recall, and coverage against genuinely adjudicated labels. Actual occupancy requires board keypoint geometry, body footpoint association, observe phase and owner, and explicit visibility. Never turn a candidate-only detector into forced complete board labels.

## V1 completed benchmark (IoU ≥ 0.50)

| Benchmark | Body references | Heuristic TP / F1 | Learned TP / F1 |
|---|---:|---:|---:|
| Held-out synthetic IID | 686 | 141 / 0.157 | 420 / 0.680 |
| Shifted synthetic | 1011 | 129 / 0.104 | 367 / 0.462 |
| Legacy diagnostic 6 | 61 | 16 / 0.241 | 5 / 0.116 |
| Legacy unused 6 | 45 | 33 / 0.541 | 9 / 0.220 |
| All legacy 12 | 106 | 49 / 0.384 | 14 / 0.167 |

**Result:** synthetic marker and body localization improved substantially, but real historical body proxies degraded. The learned detector is *not* suitable for promotion; use as offline experimental review suggestion only. The untrained heuristic also fails the proposed high-recall production gate. No real marker ground truth is available.

To reproduce only the included synthetic suites without legacy input files, use `python benchmark.py --synthetic-only`; this writes separate result files instead of overwriting the original report. For downstream human annotation, `python export_review_queue.py --model v1` produces historical_review_queue.jsonl (211 unreviewed candidates, no ground truth read by exporter). V2 follows the same contract. Neither candidate score nor projected box is a certified observation. Reviewers may reject candidate bars, correct inferred body bounds, and add missed units independently.

Training and benchmark rasters are 640×640. Although the utility accepts other image sizes, the hard proposal bounds and learned spatial features were not validated at other scales. For a native video workflow, route verified layout/resolution profiles and evaluate crop/scale choices with coordinate transforms; do not resize widescreen footage to a square by stretching.

V2 follow-up in `v2/`: procedural domain randomization improves synthetic box F1 substantially, but V2's complete learned regression transfers even worse to the 12 legacy diagnostics. A prespecified hybrid with V2's learned marker gate and the original heuristic body projection reduces unmatched candidates with a small recall loss; it remains a manual-review-only proposal. See COMPARISON.md. Both versions are preserved with frozen weights, separate benchmarks, and full per-frame predictions.
