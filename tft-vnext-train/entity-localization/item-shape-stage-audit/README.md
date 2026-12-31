# Item-like square localization: stage-loss audit

Immutable item_shapes trace on 18 previously retained nonqualifying 1280×720 development stills, 167 selected approximate visible item-like region boxes. All source and item crop hashes verified. Source metadata has 116 approximate body-adjacency candidate references and 51 unknown association, **zero** actual known item identities, verified holder relation or exhaustive inventory. This is proposal geometry only, not verified occupied-slot detection or equipped items.

| Stage | Hypothetical coordinates or actual candidates | IoU≥.50 matches /167 | Center≤6px matches /167 |
|---|---:|---:|---:|
| Full-raster same lattice (geometry only) | 7,233,156 | 167 | 167 |
| Existing dense ROI (geometry only) | 4,443,552 | 164 | 167 |
| All per-scale local maxima | 79,358 | 138 | 159 |
| Fixed per-scale top92 | 9,936 | 133 | 150 |
| Uncapped greedy cross-scale NMS (IoU>.20) | 3,723 | 64 | 127 |
| Cap128 | 2,304 | 52 | 118 |
| Cap64 | 1,152 | 34 | 92 |
| Cap32 | 576 | 21 | 63 |
| Cap16 | 288 | 16 | 45 |

Counts are summed over all 18 sources. First two stages are unrealistically broad geometry-only search coordinates, not actual model proposals. Matching is separate maximum cardinality for IoU and center distance; no actual equipment or entity inference. Per-reference compatibility counts equaled one-to-one totals here. Dense lattice was enough to overlap every selected region if search covers the whole source, but existing ROI loses three IoU-compatible refs and no center-compatible ones, so search area is not the main bottleneck. **The primary first loss is existing cross-scale IoU>.20 NMS: 69 initial IoU losses and 23 center losses** after top92; peak selection loses 26/8 and top92 only 5/9. Near-reference centers are much better retained than compatible square boxes, consistent with incorrect retained scale or suppression, not a demonstrated causal identity.

At cap64 only 34 IoU matches vs 92 center hits; many nearby geometry cues do not produce correct square coverage. Before NMS, 89/116 adjacency-candidate and 44/51 relation-unknown refs have an IoU-compatible proposal; after NMS only 43/116 and 21/51, and cap64 24/116 and 10/51. These are existing spatial-hint strata, not actual equipped/holder relations. Every selected reference minimum native side is 12 to under24px, none elongated above1.5 aspect; no reference evidence for under12px, larger or elongated geometry. No inference of other visible or empty slots.

**Next:** this diagnosis is distinct from body/health-ridge peak failure. A separately predeclared item-specific scale-aware suppression experiment may be worth testing on the existing development scope, but only if it holds the final cap fixed and avoids more duplicate hypotheses. No heuristic tweak is tested here and no default change. Real item-slot labels and identity remain absent. Unmatched candidates are not measured false positives because source review is partial.

Introspection mirrors original score, maxima, per-scale truncation, NMS and projection; actual frozen item_shapes output dictionaries checked exactly at caps16/32/64/128 on all old source images and generated fixture. Three source-free tests passed. Run python -m unittest -v test_trace; python audit.py. Tracing intentionally enumerates a massive hypothetical geometry grid; not a runtime path and not timed. Public allowlist only original code, hash pins and aggregate counts; no actual images, private rows, source IDs, score maps or predicted boxes.
