# Why wider candidate routing did not solve arena transfer

A fixed spatial quota was tested once against the original rank prefix, using identical candidates and a maximum-cardinality, one-to-one IoU ≥ 0.5 assignment. The active model was not changed.

| Independent source set (previously reviewed) | Partial body boxes | Cap 8, original → routed | Cap 16, original → routed | All unmodified proposals (max 40/frame) |
|---|---:|---:|---:|---:|
| Five varied-arena preview stills | 58 | 10 → 9 | 13 → 11 | 18 of 58 from 193 |
| Five earlier comparison stills | 50 | 25 → 22 | 33 → 31 | 33 of 50 from 160 |

**Decision: reject routing.** On varied arenas, reranking alone cannot place more than 18 reviewed bodies with this pool. Even allowing every box to take its paired reference dimensions without moving its center, or retain original dimensions, only permits 22 matches. Allowing reference centers instead while retaining box size, or the original placement, permits 57. This latter diagnostic is intentionally allowed to teleport candidates anywhere, so it is a size-compatibility ceiling, **not** evidence that an implementable detector can localize 57. Neither oracle is used at inference. Comparison ceilings are 39 and 48 respectively.

**Next useful experiment:** obtain source-approved, spatially diverse body/visible-anchor annotations; compare alternative candidate-center proposal methods rather than reordering this frozen pool. Do not infer champion, equipment, cell, precision or exhaustive recall: these are selected partial labels, ten old diagnostic stills, no new training and no external validation. Timings were not measured in this run.

Reproduce with `python -m unittest discover -v; python audit.py` in this directory. Requires NumPy, SciPy, Pillow, frozen sibling fast_ridges code, both original private reference ledgers and matching frames. The report verifies predictor and protocol hashes, every source/crop hash, ten distinct sources and exact rank-prefix equivalence. Only derived aggregate numbers and source code in public allowlist.
