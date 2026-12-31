# Generated-only four-slot versus single-slot learned comparison

Wholly original abstract 192x128 synthetic shape fixtures, not TFT footage, game assets, real data or a real benchmark. Common dataset used the exact same sealed independently seeded 32 training /12 calibration /16 locked stills for both heads, 57/19/33 complete body boxes and 8/3/4 genuine empty frames. Identical seed 20261231, fresh random initialization, 160 actual AdamW updates, batch2, LR .001, two CPU threads, cap100. Independent calibration completed before locked test; no model selection or tuning.

| Common generated locked result (33 refs) | TP/FP/FN | Precision/recall | AP50/AP75 | Threshold |
|---|---:|---:|---:|---:|
| Single-slot V1 | 33/0/0 | 1.000/1.000 | 1.000/.310 | .10 |
| Four-slot V2 | 29/4/4 | .879/.879 | .941/.204 | .50 |

V1 won this simple collision-free synthetic task at fixed budget; both had 33 thresholded candidates, no false regions on four empty locked frames. Even V1 has much weaker AP75 than AP50. This is actual learned synthetic-box accuracy, NOT gameplay accuracy.

Separate V2-only crowd cohort: same image counts and budget, distinct seeds/groups, each of 45 positive generated frames contains four isolated tiny shapes in one stride8 cell plus one separate shape. V1 rejects all 45 positive sources and accepts only 15 empty controls; V1 was not trained/tested on this inadmissible cohort. V2 accepts all 60 (225 explicit generated boxes), with 120/45/60 refs in train/cal/locked. V2 locked 52 TP/11 FP/8 FN on 60 generated targets, precision .825, recall .867, F1 .846, AP50 .839, AP75 .423, threshold .30, 63 thresholded candidates, all four empty frames with no false region. This demonstrates learned behavior on artificial collisions but no comparison with unavailable V1 crowd accuracy.

## Matched resolution resource diagnostic

Common-cohort trained weights, exact same generated deterministic noise tensors W1152xH640 and W1280xH720 (no padding beyond requested dimensions), CPU threads2, two warmups and ten measured alternating calls per arm/resolution. Geometry-only raw capped outputs (100 candidates), not calibrated detections. No decode/hash/identity/OCR or full game pipeline.

| W×H/model | p50/p95 ms | Fresh process peak RSS KiB | Increment over pre-input HWM KiB |
|---|---:|---:|---:|
| 1152x640 V1 | 36.863/44.324 | 400136 | 91864 |
| 1152x640 V2 | 43.727/48.580 | 406568 | 98144 |
| 1280x720 V1 | 44.891/102.731 | 420700 | 112400 |
| 1280x720 V2 | 43.599/51.047 | 428532 | 120244 |

Initial ru_maxrss values were parent-inherited high water and discarded; final rerun uses Linux /proc VmHWM in isolated subprocesses launched before the shared timing process initializes Torch. Includes Python/Torch/model/input/allocator, not GPU VRAM or isolated model peak. Before-input RSS around 308K KiB. V2 uses somewhat more peak memory; latency mixed with only ten samples, not robust tails or a full-pipeline claim. No gameplay accuracy or speed claim.

Reproduce with python -m unittest -v test_fixtures; python learned.py private/generated-comparison; python resource_compare.py private/generated-comparison. Two tests pass for deterministic fixtures, disjoint cohorts and structural gates. Actual three child train/calibrate/locked runs complete, receipt/update verification. Code, aggregate generated metrics and resource reports only; no generated images or checkpoints, private rows or receipts published. Existing defaults unchanged and V2 remains generated-only; independent rights-approved exhaustive gameplay data is still needed.
