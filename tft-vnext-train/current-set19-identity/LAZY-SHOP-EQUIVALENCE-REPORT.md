# Identity-first low-resolution computation policy

This is a logical short-circuit of the existing frozen low-resolution branch, not a new classifier. It runs native geometry, art and upper-art agreement before any expensive multi-view price request. If identity is still withheld, it reads the two trait icon ranks and checks whether any exact catalog price could possibly make their intersection the singleton original top-ranked art candidate. Only if the price can affect the name is multi-view OCR necessary. The catalog price itself is never an observed price. Any skipped price is null with explicit `not_attempted_identity_only` status. Caller may select explicit `all_prices=True` for the original price coverage at much higher compute. Both modes keep all canonical IDs null.

The optimized geometry uses the same thresholds and profile coordinates, replacing repeated dark-divider pixel loops with a cropped native integral image and preserving original floating-point percentile implementation. Seven generated contract tests passed: 48 random/native profile fixtures across both sizes, exact quantile checks, price skip/attempt with unique/disagreeing/ambiguous trait intersections, explicit all-price option. No recognition threshold tuning.

## Equivalence replay, not new accuracy evaluation

On the eight already scored prospective source images (native 640×360), every geometry output and every art-upper/fused review candidate matched the previous branch exactly across an initial check and five repeats per frame/policy. The known 15/22 name agreement is unchanged, not a new result or independent score. All-prices output matches the original price outputs exactly. Identity-only mode required **0 of 25** localized slot price attempts on these eight frames. It intentionally omits all 22 known-price observations; original/all-prices retains 9/22 correct, 0 wrong, 13 withheld. This is a price coverage tradeoff, not an OCR improvement. Skipped values are not counted as empty or as known correct.

| Five repeated warm runs per source | Original | Lazy identity only | Lazy all prices |
|---|---:|---:|---:|
| All-frame p50 | 65.96ms | 8.09ms | 71.38ms |
| All-frame p95 | 170.47ms | **14.56ms** | 163.18ms |
| Visible-shop p50 | 120.64ms | **9.87ms** | 121.47ms |
| Visible-shop p95 | 186.09ms | **16.69ms** | 173.10ms |

40 timed samples per policy, fixed rotating order in same process, 25 visible-shop samples per policy. All-frame p95 reduction 11.7×, visible-shop p95 reduction 11.2×. Warm CPU timings include all attempted crop/geometry/art/icon/OCR computation but exclude raster decode/model initialization; workload-specific, not guaranteed full-video throughput. Shared compute variability; exact output equivalence was asserted each run. No separate held-source result yet. No source images, per-row annotations, model weights, official icons or raw predictions included; reproduction requires existing local authorized review manifest and reference assets.
