# Exact center lineage and ambiguous size hypotheses

This source-local geometry review artifact distinguishes **multiple sizes at exactly the same proposal anchor** from additional potential center locations. No bbox-overlap-only merge or physical-object assertion. The exact source SHA, original normalized square-lattice center and rounded native-pixel anchor bind a group; no cross-source grouping. Existing .20 suppression and scores remain unchanged. Primary is first retained hypothesis at each exact center, in original NMS order; preserve all suppression decisions. At most one highest-ranked distinct raw same-center size alternative. No ground truth selects an alternative at inference. One group at most matches one reference in evaluation; the best-alternative assignment is an optimistic geometry oracle, not an actual detector prediction or selected scale.

18 retained prior 1280×720 development stills and 167 selected approximate visible item-like geometry refs. Exact source/crop hashes, original frozen item_shapes cap16/32/64/128 parity. No new real input, training, item identity or occupancy proof.

| Exact group cap / frame | Total groups | Total box alternatives (primary included) | Groups with secondary | Primary IoU / center matches (167 refs) | Best-of-group IoU oracle / center oracle |
|---|---:|---:|---:|---:|---:|
| 16 | 288 | 454 | 166 | 16 / 45 | 31 / 45 |
| 32 | 576 | 883 | 307 | 21 / 63 | 39 / 63 |
| 64 | 1,152 | 1,705 | 553 | 34 / 93 | 56 / 93 |

Maximum cardinality IoU≥.50 and native projected bbox center≤6px separately, treating all alternatives at same exact center as one review hypothesis. At 64 groups, 553 (48%) have a second possible size, enough to change the optimistic IoU geometry ceiling from 34 to 56 without increasing the center budget. **Actual primary IoU remains 34**, not 56. Each group is only an alternative-size review packet; human-selected or learned scale needed to attain any of the oracle coverage. Center counts barely differ from old cap64 because no attempt is made to re-rank or add spatially distinct centers. Common rounded native anchors (rather than rounded bbox midpoint) matched 91 centers at G64; individual bbox midpoint rounding explains why these counts differ slightly.

| Comparison at G64 | Distinct center groups | Total boxes | One-per-group best IoU / center oracle |
|---|---:|---:|---:|
| Frozen old cap64 | 1,141 | 1,152 | 34 / 92 |
| Exact center grouping, own actual box budget | 1,152 | 1,705 | 56 / 93 |
| Frozen old prefix with same actual total boxes (per frame) | 1,694 | 1,705 | 42 / 106 |
| Frozen old cap128 (same maximum total box allowance) | 2,290 | 2,304 | 52 / 118 |

The grouped variant's extra alternative hypotheses deliberately trade center diversity for size ambiguity. At equal actual box budget it offers higher *oracle* IoU but fewer reviewed center hits than simply spending candidate slots on different locations. The old baseline itself occasionally emits different scales at an identical anchor (11 such groups at cap64), but one-per-group vs ordinary individual-box maximum-matching counts coincide in these partial diagnostics. Lower G16/32 both show parallel behavior: oracle IoU31/39 vs same-actual old20/29, but center45/63 vs56/83. No real precision, complete occupancy, equipped-item room, duplicate physical-object status or holder identity can be established with these incomplete source reviews.

## Runtime and contract

36 warmed full image read/decode+score+proposal calls per arm, alternating rotated order over the 18 sources, cap64 old 82.851ms median /102.307 p95, cap128 old 88.576/101.524, exact-center group64 82.776/101.975 (shared CPU). Group packet imposes no measurable large penalty here, but these are small descriptive geometry-only timings, not real full-pipeline throughput. No source rows, coordinates, model predictions, identity or occupancy fields become known.

Four generated tests passed for strict same-lattice grouping, one-group→at-most-one-reference assignment, source/cap validation and exact frozen baseline parity. This can be a source-local opt-in ambiguity-aware review packet, not a promoted detector or measured accuracy gain. No more heuristic selection based on old partial labels; use actual authorized exhaustive reviews to learn/adjudicate size and verify spatial/duplicate precision. Reproduce python -m unittest -v test_grouping; python audit.py. Public allowlist contains original code, tests, dependency hashes and aggregate only.
