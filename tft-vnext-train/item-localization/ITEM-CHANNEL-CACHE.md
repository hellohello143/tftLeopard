# Optional item-slot feature channel reuse

`features(..., cache_channels=True)` and `predict_many(..., cache_channels=True)`
reuse the per-pixel channel reductions for overlapping regions of the original
24×24 slot-hint inner/context rasters. Copies to contiguous 2-D reduction
intermediates preserve the original arithmetic, including the subsequent
statistics. The default and CLI remain unchanged. No new scoring policy,
threshold, identity assignment, geometry verification or canonical occupancy
claim is introduced.

Across 80 deterministic original generated scenes (ordinary and challenge),
all 1,421 feature vectors matched the saved prior implementation byte-for-byte;
2,842 complete candidate rows in both heuristic and existing synthetic-trained
model modes matched canonical JSON exactly. The new source-safe stub
regression also tests clipped and invalid hints in both modes.

| Hints | Mode | Ordinary p50 / p95 (ms) | Cached p50 / p95 (ms) |
|---:|---|---:|---:|
| 12 | heuristic | 19.269 / 20.625 | 15.767 / 17.011 |
| 12 | existing model | 43.760 / 49.265 | 39.672 / 42.172 |
| 24 | heuristic | 38.211 / 40.036 | 30.631 / 34.248 |
| 24 | existing model | 65.367 / 68.122 | 57.850 / 60.987 |
| 48 | heuristic | 78.953 / 87.144 | 64.727 / 67.306 |
| 48 | existing model | 104.705 / 193.739 | 92.256 / 103.679 |

Timing measures the complete slot-hint `predict_many` computation on one
generated challenge raster per configuration, with repeated hints when
needed to reach the target count. Three warmup pairs and 30 interleaved
measured pairs, one OpenBLAS and OMP thread. These are isolated CPU
computations, not full-frame/video timing, independent accuracy evidence,
or gameplay detection. No original game media or model weights are published.
