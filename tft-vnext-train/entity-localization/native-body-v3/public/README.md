# Marker-independent original-procedural body proposal attempt: negative result

This experimental model is **not a recommended runtime model**. It was trained exclusively on original geometric proxies, with multi-scale integral features and shallow histogram gradient boosting. No real screenshot, unit identity, game asset, or private source label was used for training. The body proposal model and operating threshold were frozen independently before any real diagnostic inference.

Generated hard-heldout: 178/215 matches, precision 36.1%, recall 82.8%, F1 0.503. The real domain gap is severe.

| Same 18 predeclared static preview sources | Matched / 221 | Proposals | Label-relative P | R | F1 | Warm p50 / p95 |
|---|---:|---:|---:|---:|---:|---:|
| Frozen prior v2 optimized marker hybrid | 30 | 155 | 19.35% | 13.57% | 0.160 | 111.9 / 262.6 ms |
| Procedural marker-independent v3 | 16 | 1,357 | 1.18% | 7.24% | 0.020 | 832.3 / 1546.0 ms |

The 18 sources were selected for private diagnostic review; exactly six sources/77 bodies independently visually corroborated by the root reviewer (not redrawn), the remaining 12/144 first review only. The same selected sources had no exact overlap with previous six body-geometry samples. Static publication capture patch/match independence remain unverified, the coarse visible reference is incomplete, and unmatched proposals are not necessarily false-positive units. No identity labels or occupancy facts were promoted.

On the independently corroborated six, v2: 11/77 matches, 58 proposals (F1 0.163), v3: 9/77, 480 proposals (F1 0.032). This failure is compelling evidence against scaling this procedural model. Keep prior model frozen and seek real permitted body training, segmentation or generic pretrained visual features instead.

All real media/labels/candidates remain private. Code can reproduce synthetic training on original geometry. The proprietary source pixels and reviewed body coordinates are intentionally absent.
