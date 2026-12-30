# TFT quality bench + evidence desk

Open **reviewer.html** locally to annotate authorized footage without sending any video to a server. Export drafts as newline-delimited JSON, inspect, and adjudicate before promotion. [Field manual](ANNOTATION.md) • [Dataset card and scoring contract](DATASET_CARD.md).

## Run

Python 3.9+; the metrics and fixture tests need only the standard library. From this directory:

```sh
python3 -B evaluate.py fixtures/synthetic_eval.json --stratum pov
python3 -B -m unittest -v test_quality
python3 -B bootstrap.py fixtures/synthetic_eval.json --task answer --split test
```

The built-in sample has **16 synthetic records** in three invented groups. Numeric checks at thresholds 0.5 confidence, 0.5 IoU, 500 ms: OCR 3/7 character edits; detections 1 TP / 2 FP / 1 FN; temporal events 1 TP / 3 FP / 2 FN; scalar answerable coverage 2/3, answered exact 1/2, unsupported claims 1 of 2 unavailable cases. Bootstrap interval is suppressed because this toy has fewer than ten match groups. Not a measured extractor or TFT model performance.

`python3 -B make_fixture.py` deterministically regenerates the input. Informative class/timing thresholds are CLI arguments (`--threshold`, `--iou`, `--tolerance-ms`); `--stratum pov` or another metadata key adds per-slice counts. Partition or tag difficulty modes explicitly; compare fixed tasks, not arbitrary samples across patches. For production export create one row for each gold evaluation unit independent of prediction availability. See the card for match/split grouping, coordinate, clock and confidence definitions.

**Optional UI smoke:** install Playwright Python, system Chromium and ffmpeg, then run `python3 -B test_reviewer.py`. Set `CHROMIUM_BIN` if the browser binary is not system Chromium. The test generates a flat colored 2-second WebM, loads it in the local UI, seeks, draws an evidence rectangle, rejects invalid hidden values, exports two rows, checks 390px layout/zero remote page requests, and removes temporary files. No real game footage required.
