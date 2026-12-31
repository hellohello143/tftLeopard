# Exact regular-grid stride slices for item-like shape proposals

The existing detector uses float64 summed-area tables and computes six half-open rectangle means per candidate scale via full dense advanced-index meshes. Initial four-frame profile isolated the rectangle gather as ~31% of total measured time. Regular step-two center geometry permits direct stride-two array views into those same integral planes. The optimized implementation retains float64 accumulation, corner subtraction order and exact area denominator; replaces dense indexing only. No change in image conversion, resize, feature score, thresholds, local maxima, stable top indices, ranking, NMS, proposal caps, projected source boxes or semantic abstention. No reuse across frames or omitted processing.

## Exact parity

22 already disclosed development rasters: prior 18 1280×720 and four 1024×576 editorial prelaunch frames, exact frozen byte hashes. Raw parity checked **792 rectangle planes (32,586,048 float64 values), 132 score maps, local maxima masks and 12,144 ordered top indices** bit-for-bit. All 132 serialized payloads across caps zero, 1,16,32,64,128 identical, 5,302 candidate rows equal including exact floating scores and unknown identity/equipped/holder data. Additional timed cap64 output equality on every call. Three generated contract tests (including flat/ties, noise, aspect and bounds) passed. No new accuracy or recognition result.

## Timings

Thread budget one for OpenBLAS, OMP and MKL. Each timed call includes file open/read/decode and complete geometry including score/rank/NMS/result dictionary creation. Fresh-frame first-call order alternates across source rasters; hashes were checked before timings and module imports already occurred, so not cold OS or process startup. Warm calls alternate across arms for each frame.

| Cohort | Calls per arm | Baseline p50/p95 ms | Stride p50/p95 ms |
|---|---:|---:|---:|
| All, first on each frame | 22 | 130.949 / 279.350 | 104.436 / 150.991 |
| All, warmed | 66 | 134.234 / 254.346 | 100.423 / 138.334 |
| Prior 18, warmed | 54 | 135.617 / 232.792 | 100.423 / 130.975 |
| Editorial 4, warmed | 12 | 131.088 / 318.173 | 98.856 / 144.769 |

Warm median reduced by approximately 25%, p95 by 46% on shared CPU. Four-frame reprofile with complete file calls: rectangle own time 182.703→45.045ms, profile total 546.837→395.828ms. Other stages untouched. Timing is descriptive and excludes identity/HUD/full end-to-end state pipeline. This does not meet the user's complete fast-accuracy target and does not qualify independent generalization.

Use optional `item_shapes_stride(image,cap)`; default unchanged. Reproduce with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B benchmark.py`; generated tests `python -B -m unittest -v test_stride`. Code, protocol, tests and aggregates only; no images, predictions, reference rows or private model weights. No automatic promotion or push.
