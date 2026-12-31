# Smaller local peak neighborhood: reject

One predeclared alteration to the frozen score-map pipeline: local-maximum neighborhood 5×15 → 3×9. Score response, threshold >12, stable ordering, generic box projection, existing greedy suppression and candidate caps unchanged. Exact original output checked on all ten previously retained source/crop-hash-bound diagnostic frames and original generated fixtures. No new learning, labels or tuning.

| Stage | Varied arena original → smaller hypotheses | Arena IoU / center matches (58 refs) | Comparison original → smaller hypotheses | Comparison IoU / center matches (50 refs) |
|---|---:|---:|---:|---:|
| Raw thresholded local peaks | 844 → 1228 | 27/34 → 31/38 | 362 → 418 | 36/41 → 37/42 |
| Uncapped after greedy suppression | 529 → 575 | 23/31 → 23/31 | 275 → 284 | 34/39 → 34/39 |
| Cap40 | 193 → 195 | 18/24 → 18/24 | 160 → 162 | 33/36 → 33/36 |
| Cap16 | 80 → 80 | 13/17 → 13/17 | 80 → 80 | 33/36 → 33/36 |
| Cap8 | 40 → 40 | 10/12 → 10/12 | 40 → 40 | 25/27 → 25/27 |

Maximum-cardinality IoU≥.50 and center distance≤8 px are independently matched. Raw peaks increased by 45.5% in the challenge set with four additional reviewed IoU matches and four center matches, but all aggregate gains vanished under *unchanged* greedy suppression and capped ranking. This does not establish that the exact same reference identities matched (only cardinality). A narrower local maximum neighborhood alone is therefore not a budget-efficient solution, and **fails the predeclared cap16 improvement gate**. Cap40 also produces two more unmatched-to-review hypotheses on each cohort at identical aggregate match count; these are not measured false positives.

| p95 geometry-path ms | Arena original / smaller | Comparison original / smaller |
|---|---:|---:|
| Cap8 | 13.274 / 13.492 | 15.652 / 33.551 |
| Cap16 | 13.918 / 15.062 | 13.781 / 13.089 |
| Cap40 | 12.851 / 13.504 | 14.268 / 14.826 |

Five warmed file read/decode+geometry calls per arm/corpus/cap, shared CPU. Tiny latency samples cannot establish throughput changes; no full pipeline timing or accuracy. Do not change the default; these old partial labels do not justify further post-hoc peak/suppression parameter tuning. Stronger source-reviewed supervised localization is still the appropriate next dependency.

Three generated tests passed, all exact source hashes/crop hashes and frozen original output prefixes checked. Run python -m unittest -v test_peaks; python audit.py. No private rows, source imagery, score maps or predictions in public allowlist.
