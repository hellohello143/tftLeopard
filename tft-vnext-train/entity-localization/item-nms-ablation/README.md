# Fixed .50 item NMS: improved overlap, but fails center-diversity gate

The earlier item stage audit identified existing cross-scale suppression as the dominant item-like square geometry loss. This predeclared alternative changes only normalized-coordinate greedy suppression from IoU>.20 to IoU>.50; score calculation, 5×5 local maxima, per-scale top92, rank order, box projection and candidate caps identical. Exact duplicate normalized boxes are suppressed by both. Old frozen source/crop hashes verified on all 18 retained nonqualifying 1280×720 diagnostic stills and 167 selected visible item-like region candidates. Not actual item identity, equipment, holder, complete occupied-slot or inventory truth.

Same raw candidate pool: 9,936 candidates, 133/167 IoU matches and 150/167 center matches before NMS. Matching is separate maximum cardinality at IoU≥.50 and native body-icon center distance≤6px. Capped results:

| Budget | Proposals original → .50 | IoU matches original → .50 | Center matches original → .50 |
|---|---:|---:|---:|
| Uncapped | 3,723 → 6,089 | 64 → 108 | 127 → 149 |
| 128 | 2,304 → 2,304 | 52 → 65 | 118 → 111 |
| 64 | 1,152 → 1,152 | 34 → 46 | 92 → 89 |
| 32 | 576 → 576 | 21 → 28 | 63 → 60 |
| 16 | 288 → 288 | 16 → 17 | 45 → 38 |

**Decision: reject under predeclared gate** (primary cap64 required improved IoU without center loss). A looser threshold preserves far more geometrically compatible square sizes in the uncapped pool and more matching boxes at fixed budget, but fewer distinct reviewed center locations at every evaluated cap. It spends ranking slots on overlapping hypotheses: rounded-native IoU>.20 pair counts at cap64 grow 4→329, at cap32 1→131, at cap16 1→49. At cap128 29→982. Rounded-native IoU>.50 pairs cap64 0→3 (normalization/rounding can alter IoU after suppression). Exact rounded-native duplicate pairs remain zero. Unmatched-to-review candidates at cap64 are 1,118→1,106 by IoU but 1,060→1,063 by center; neither is measured false positives because labels are incomplete. Nothing proves the crowded proposals are wrong items or that every new matching square is an equipped item.

36 warmed full read/decode+proposal-only CPU calls per arm at cap64: median/p95 80.932/91.409ms vs 80.349/103.800ms. No full TFT pipeline timing, no throughput gain claim. The result indicates a scale-versus-spatial-diversity tradeoff; do not tune more thresholds against these correlated partial labels. A source-approved independent exhaustive icon/slot review set is needed to assess duplicate precision, visible coverage and candidate routing. Keep default unchanged; not a qualification result or promoted candidate.

Three generated tests passed for baseline parity, alternate threshold/exact duplicate control and valid cap/size constraints. Exact original output dictionaries at caps16/32/64/128 on every retained source; timing repeat results checked exactly. Reproduce python -m unittest -v test_nms; python audit.py. Source-only allowlist retains aggregate numbers, frozen hash pins and original code/tests; no actual images, source rows, scores or identities.
