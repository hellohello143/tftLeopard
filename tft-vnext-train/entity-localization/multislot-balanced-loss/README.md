# Fixed four-slot negative focal weighting: reject

A separate generated-only V2 training-loss arm. Same four-slot architecture, deterministic target assignment, regression terms, raw no-NMS decoder, full reviewed source contract, same model initialization and independent calibration/locked gates. Only change: valid negative-slot focal BCE contribution multiplied by 1/4, positive focal term unchanged. No new suppression or confidence gate, no loss reweight search. Three unit tests confirm exact quarter negative center gradient, identical positive/regression gradients, padding zero, identical architecture (95,380 parameters) and empty-scene quarter loss. Existing V1/V2 untouched.

Fresh wholly original artificial common and crowd 192×128 shape cohorts, new disjoint source seed families 71000–73000/81000–83000. Each exact same sealed split 32/12/16 train/calibration/locked generated stills, per cohort, across original versus weighted V2. Same optimizer LR .001, batch2, seed20270102, exactly 160 updates, CPU threads2. Distinct model/loss descriptor hash, exact checkpoint and split/calibration receipts. Old locked data not opened; both current calibration receipts created before their new locked test. No old test tuning or model selection.

| Generated locked cohort | Original / weighted threshold | Original TP/FP/FN → weighted | Original/weighted F1 | Original/weighted AP50 | Original/weighted AP75 |
|---|---|---|---|---|---|
| Common (27 refs) | .4 / .6 | 25/3/2 → 24/8/3 | .909 / .814 | .976 / .886 | .384 / .204 |
| Crowd (60 refs) | .3 / .4 | 48/16/12 → 40/23/20 | .774 / .650 | .735 / .512 | .210 / .175 |

The lower negative weighting harmed both generated cohorts: poorer recall, more false candidates and lower AP. All four empty controls in each locked cohort had no false regions for either arm. At common locked calibrated thresholds 28→32 candidates and crowd 64→63, despite worse matching. Reject the weighting. No adjustment to the chosen factor, no further test-based optimization. This is actual learned performance on simple generated non-game geometry, not TFT accuracy.

## Resource diagnostic

Same model architecture and raw decoder, exact generated input raster dimensions, common learned checkpoint each, CPU2 threads, two warmups then ten rotated timed calls/arm. Full tensor→raw cap100 candidate path excluding file read/hash/OCR/scene/identity, not gaming speed.

| Native input | Original median/p95 ms | Weighted median/p95 ms |
|---|---:|---:|
| 1152×640 | 48.521 / 64.316 | 47.663 / 53.412 |
| 1280×720 | 50.999 / 52.596 | 49.108 / 52.504 |

Actual training durations common 1.98/2.60 seconds, crowd 2.58/2.67 seconds on shared CPU. No meaningful workload advantage claimed. The initial resource-only Python import failed after all four sealed training/calibration/locked child processes succeeded; fixed the local import path and re-read verified completed receipts, ran only the resource diagnostic, no retraining/retesting/tuning model.

Reproduce python -B -m unittest -v test_loss; python -B experiment.py private/new-generated-comparison. The recover-completed flag verifies existing receipt bindings and runs resource only after already successful sealed stages; never used to change trained models. Generated-only gate explicit; public source/test/aggregate package excludes actual images, private receipts, raw predictions and checkpoints. No real media, model deployment, default change or claim of real accuracy.
