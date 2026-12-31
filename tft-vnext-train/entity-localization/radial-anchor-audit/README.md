# Marker-independent directional vote centers: negative retrospective result

Three-scale RGB gradient direction voting locates potential centers by opposing edge orientations instead of horizontal marker ridges. It is a computational geometry experiment, not a learned detector or a substitute for supervised body data.

All ten previously retained diagnostic sources and their selected crop hashes matched. Each arm uses the same 8/16 candidate budget; IoU is maximum cardinality at ≥.50; body-center within 8 native pixels is separately matched. Center hits do not prove correct body boxes. Candidate totals are 40 or 80 per arm/corpus.

| Retained source set | Budget | Frozen ridge IoU / center | Radial IoU / center | Hybrid IoU / center | Ridge / hybrid p95 ms |
|---|---:|---:|---:|---:|---:|
| 58 selected boxes, varied arenas | 8 | 10 / 12 | 1 / 3 | 8 / 10 | 13.03 / 83.05 |
| 58 selected boxes, varied arenas | 16 | 13 / 17 | 3 / 6 | 11 / 15 | 13.48 / 85.81 |
| 50 selected boxes, comparison | 8 | 25 / 27 | 4 / 4 | 14 / 15 | 14.73 / 92.61 |
| 50 selected boxes, comparison | 16 | 33 / 36 | 6 / 7 | 27 / 28 | 14.24 / 87.66 |

**Reject** under the predeclared gate. Radial and hybrid fixed-budget arms regress strongly. A loose retrospective full-union ceiling does reveal complementary centers, but not enough for promotion:

| Corpus | Ridge pool | Radial pool | Union pool |
|---|---:|---:|---:|
| Varied arenas | 18 IoU, 24 center / 193 hypotheses | 10 IoU, 15 center / 200 hypotheses | 25 IoU, 34 center / 393 hypotheses |
| Comparison | 33 IoU, 36 center / 160 hypotheses | 14 IoU, 15 center / 200 hypotheses | 38 IoU, 44 center / 360 hypotheses |

The non-budget-equivalent union adds seven IoU matches and ten center hits on varied arenas, but still misses 33 of 58 selected bodies by IoU and leaves 368 hypotheses unmatched to those partial reviews. On comparison, the union adds five IoU matches and eight center hits while leaving 322 hypotheses unmatched. These unmatched counts are not measured false positives: other actor-like regions were not exhaustively annotated. The arena bench subset improves only from 1/8 to 2/8 at union-pool IoU; both cap16 baseline and hybrid stay 1/8. Directional symmetry cannot distinguish board ornament, interface, effects and compact units without stronger semantics.

Timings include read/decode and geometry only (no OCR, identity, temporal pipeline or hash serialization); 15 postwarm calls per arm and corpus, shared machine. No training, source acquisition or newly independent validation; no claims about ownership, deployment, cell assignment, occupancy or champion identity. Do not change the default. Obtain authorized, source-diverse supervised body and center annotations rather than expanding heuristic proposal budgets again.

Reproduce `python -m unittest discover -v; python audit.py`; requires Pillow, scipy, numpy, frozen sibling code, private reference ledgers and corresponding source files. Exact repeat predictions were checked for every timing call. Public allowlist excludes all actual images, source-level predictions and row data, retaining only aggregate counts and original code.
