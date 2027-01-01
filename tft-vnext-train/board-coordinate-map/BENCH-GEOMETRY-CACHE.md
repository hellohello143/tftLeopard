# Optional reviewed bench geometry cache

Python calls to `map_frame(..., cache_bench_geometry=True)` can reuse validated
bench polygon edge vectors, norms and orientation during one frame with multiple
observations. The default, CLI, timestamp/source binding, calibration, candidate
scoring, abstention and output schema are unchanged. No cache survives the
frame. Every point uses the same cross product and normalization as before.

For 32 generated board profiles and 656 generated observations, complete
canonical JSON matched the original implementation in both modes. The source
tests exercise both valid polygon orientations, mixed board/bench hints,
contacts near boundaries, exact candidate/output parity, invalid convexity
refusal, empty and withheld calibration states, and input immutability. Sixteen existing board regressions also pass.

| Generated observations / reviewed slots | Ordinary p50 / p95 (ms) | Cached p50 / p95 (ms) |
|---|---:|---:|
| 12 / 4 | 5.527 / 5.951 | 4.265 / 4.640 |
| 25 / 12 | 16.267 / 17.345 | 8.522 / 9.087 |
| 40 / 18 | 33.234 / 37.810 | 14.558 / 15.751 |
| 70 / 18 (stress) | 53.024 / 59.565 | 21.551 / 23.558 |

Local CPU timings (AMD EPYC 9V74, Python 3.12.16, NumPy 2.3.5) are for complete geometry-only `map_frame` calls with five
warmups and 60 interleaved samples per configuration, NumPy/OpenBLAS limited to
one thread. Inputs were deterministic generated polygons and points. No video,
detection, OCR, live gameplay, or recognition measurements are included.
