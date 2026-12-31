# Exact per-channel directional-gradient maximum

The previous exact stride route retained the original `np.max(np.abs(np.diff(rgb, ...)), axis=2)` color-edge preparation. Profiling identified the three-channel maximum reduction as remaining bottleneck. This optional candidate changes *only* directional edge preparation: float32 per-channel subtraction of adjacent pixels into two reusable H×W buffers, absolute value, then in-place maximum. Input is finite PIL RGB uint8 converted to float32, so differences preserve exact representable values; no uint8 wrap, approximate gradient, changed signed zero or reassociation of sums. Leading padded row/column remains positive zero. Existing luminance, float64 integral sums, rectangle maps, score, ties/rank, NMS, caps and payload unchanged. The wrapper enables only the explicitly tested RGB raster sizes and uses the prior dispatcher for other input/default behavior.

## Verified parity

67 previously disclosed developer rasters, exact unique byte hashes from two already frozen cohorts, not independent matches or new supervised validation. All 37,357,056 directional gradient values, 56,256,885 SAT values, 99,239,328 rectangle values, 402 score planes, max indices and 36,984 stable top indices bit-identical. All 402 serialized payloads across caps 0,1,16,32,64,128 identical, 16,147 candidate rows. Additional timed payload parity. Four generated contract tests pass, including finite high-contrast channel ties, leading zeros, noncontiguous and degenerate dimensions, invalid dtype, exact output and opt-in fallback. No new item recognition or accuracy claim.

## Timing

Single-thread BLAS/OMP/MKL. Paired AB/BA on 45 additional retained rasters; no same-lane concurrent benchmark. Isolated prep uses already normalized RGB only, two repetitions per frame. Full route includes file open/read/decode, original downstream stages and payload. Matched stride A/A noise on same trace.

| Arm | CPU p50 / p95 ms | Wall p50 / p95 ms |
|---|---:|---:|
| Isolated stride prep, 90 calls | 36.643 / 63.657 | 36.649 / 63.663 |
| Isolated channel prep | 3.870 / 9.708 | 3.878 / 9.717 |
| Full stride route, 45 calls | 108.640 / 172.003 | 108.888 / 172.691 |
| Full channel route | 74.524 / 143.758 | 74.542 / 145.681 |

Prep faster 90/90 pairs; CPU total3.649→.418s. Full route CPU total5.321→3.703s (~30.4% lower), faster 41/45 CPU and wall comparisons, positive median delta in all nine consecutive five-source blocks. Median pair wall improvement32.196ms; A/A absolute wall jitter median19.831ms/p95 58.808ms. Promising speed gain despite shared-machine wall noise; p95 still above100ms, no full recognition pipeline qualification. Separate representative three-dimension profile: old `max` cumulative107.578ms, new `directional_max` cumulative7.737ms, total profile327.809→241.629ms. The prior stride profile also identified cumsum and PIL resize, which should be independently reprofiled before selecting another optimization.

Only opt-in path added, no default modification, no push. Reproduce exact development replay privately via OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B benchmark_channels.py; tests python -B -m unittest -v test_channels test_channel_dispatch. Source-only allowlist; no source media, raw maps, frame rows, predictions or weights.
