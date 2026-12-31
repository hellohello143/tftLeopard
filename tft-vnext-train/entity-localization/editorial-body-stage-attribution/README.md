# Editorial body miss attribution (disclosed old-development)

Same four prelaunch Set19 publisher editorial previews, one conservative creator/source family, exact 1024×576 delivered raster, prior independent preprediction review of 38 visible coarse body refs (21 board,17 bench). Same old source and frozen review hashes checked; prior mixed partial refs excluded. No new source, labels, model training, threshold changes, native/current-live qualification or accuracy. This measures where the previously reported cap16 29/38 and cap40 31/38 coverage loses compatible geometry.

| Stage | Coordinates/candidates (all4) | IoU≥.50 matches /38 | Board IoU /21 | Bench IoU /17 | Center≤12px /38 |
|---|---:|---:|---:|---:|---:|
| Hypothetical native-pixel geometry full raster | 2,047,284 | 38 | 21 | 17 | 38 |
| Hypothetical normalized full geometry | 801,820 | 38 | 21 | 17 | 38 |
| Existing dense ridge ROI | 399,828 | 38 | 21 | 17 | 38 |
| Score >12 | 6,814 | 37 | 20 | 17 | 36 |
| Local maxima 5×15 | 286 | 33 | 17 | 16 | 33 |
| Uncapped duplicate suppression | 200 | 32 | 16 | 16 | 31 |
| Cap40 | 159 | 31 | 15 | 16 | 30 |
| Cap16 | 64 | 29 | 13 | 16 | 27 |
| Cap8 | 32 | 20 | 8 | 12 | 20 |

First three stages are hypothetical unscored geometric coordinates, not actual candidates; native-pixel geometry does not run a native detector. Source normalization as in previous diagnostic: exact BILINEAR 1024→640 followed by unchanged ridge and round ×1.6. Geometric representability and ROI do not exclude any of the 38 visible refs; unknown photometric resize effects cannot be isolated without a compatible direct native1024 detector. No verified viewport/native positioning inferred.

## First absence of compatible IoU hypothesis

| First miss stage | All | Board | Bench |
|---|---:|---:|---:|
| Normalized full geometry or ROI | 0 | 0 | 0 |
| Score threshold | 1 | 1 | 0 |
| Local maxima | 4 | 3 | 1 |
| Duplicate suppression | 1 | 1 | 0 |
| Cap40 | 1 | 1 | 0 |
| Cap16 | 2 | 2 | 0 |
| Cap8 | 9 | 5 | 4 |

Thus the seven missing references at cap40 are one threshold, four maxima, one duplicate suppression and one cap40 loss (six board/one bench). The nine missing refs at cap16 add two board cap losses (eight board/one bench). Existence counts equal max-cardinality totals throughout this cohort, so no extra assignment-contention count observed; subset rematches independent, not actual entity IDs. Center metric gives separate loss distribution: threshold2, maxima3, duplicate suppression2, cap40 one, cap16 three, cap8 seven. Actual original output dictionaries verified cap8/16/40 and restored geometry matches earlier baseline exactly.

**Actionable conclusion:** challenge is predominantly board rather than bench; normalization grid/ROI representability does not explain these misses. The largest early geometry loss is local-peak selection, followed by budget allocation. Earlier independent retained arena diagnostics also showed local maxima failures, but a single previously predeclared smaller window failed to improve capped results. These old same-family editorial images do not justify another threshold/suppression tweak. Use a genuinely separate approved source-family board/bench cohort and independently complete review before any improvement claim; more labels or learned board features likely needed. Unmatched proposals unknown until exhaustive review, not measured false positives. No model default changed.

Three source-free generated geometry tests passed. Run python -B -m unittest -v test_audit; python -B audit.py. Introspection deliberately enumerates geometry and no runtime claim; prior source-normalized detector timing unchanged. Public allowlist includes aggregate, original tracing code and frozen pins only, no actual image or reference rows.
