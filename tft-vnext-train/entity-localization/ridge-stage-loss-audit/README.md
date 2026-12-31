# Where the frozen ridge pipeline loses potential body geometry

Trace mirrors the immutable fast_ridges score map, candidate threshold, local maxima, stable ordering, greedy duplicate suppression and exact generic body projection. Original file hash unchanged; exact dictionaries for original cap8/16/40 were verified against traced prefixes on all ten prior 640×360 diagnostic inputs and generated fixtures. No detector was changed or trained.

| Stage | Varied arenas: hypotheses/coordinates | Varied arena IoU / center matches (58 refs) | Comparison: hypotheses/coordinates | Comparison IoU / center matches (50 refs) |
|---|---:|---:|---:|---:|
| Hypothetical dense ROI | 499,785 | 53 / 57 | 499,785 | 45 / 50 |
| Score >12, before peaks | 51,679 | 45 / 47 | 7,930 | 39 / 43 |
| Thresholded 5×15 local maxima | 844 | 27 / 34 | 362 | 36 / 41 |
| Greedy duplicate suppression, no cap | 529 | 23 / 31 | 275 | 34 / 39 |
| Cap40 | 193 | 18 / 24 | 160 | 33 / 36 |
| Cap16 | 80 | 13 / 17 | 80 | 33 / 36 |
| Cap8 | 40 | 10 / 12 | 40 | 25 / 27 |

The first two stages are hypothetical dense/search coordinate projections, not actual proposals or deployable detectors. All counts aggregate across five frames each; maximum cardinality one-to-one, IoU≥.50 and center distance≤8px measured separately. Per-reference existence counts matched one-to-one totals on these partial reviews; first absence along the nested stages thus gives the following loss breakdown (not assignment member identity):

| First absence | Arena IoU / center | Comparison IoU / center |
|---|---:|---:|
| Dense ROI/projection ceiling | 5 / 1 | 5 / 0 |
| Score threshold | 8 / 10 | 6 / 7 |
| Local maximum filter | 18 / 13 | 3 / 2 |
| Greedy duplicate suppression | 4 / 3 | 2 / 2 |
| Cap40 | 5 / 7 | 1 / 3 |
| Cap16 | 5 / 7 | 0 / 0 |
| Cap8 | 3 / 5 | 8 / 9 |
| Survives cap8 | 10 / 12 | 25 / 27 |

**Main actionable diagnosis:** the varied arena group has many more high-response coordinates (51,679 vs 7,930), yet loses 18 geometrically compatible reviewed boxes to the local peak reduction vs only 3 on the comparison group. This is consistent with score maxima being poorly placed relative to reviewed bodies on the challenge cohort; not proof that specific clutter, occlusion or arena art caused it. Greedy duplicate suppression itself accounts for only four initial IoU losses in the challenge group. Even preserving all raw local maxima yields only 27/58 IoU and 34/58 center matches, with 844 proposals. Simply increasing the budget or removing suppression cannot solve this. Generic dense projection also cannot reach five of the 58 reference boxes with IoU≥.50 regardless of score. These known-partial diagnostic results favor new supervised localization or source-dependent feature quality over more threshold/cap tinkering.

No actual identities, exhaustive body count, occupancy, precision, false positive rate, new validation or runtime measurement. Unmatched proposals may correspond to unreviewed actors, duplicates, effects or clutter; no determination from these data. Run python -m unittest -v test_trace; python audit.py. Original sources/partial reference ledgers required locally. Three tests passed; exact source hashes and crop hashes checked; public allowlist includes aggregate only, original tracing and generated test code, no per-frame rows or scores.
