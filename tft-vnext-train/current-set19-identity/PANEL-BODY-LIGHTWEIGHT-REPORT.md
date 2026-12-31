# Target-conditioned MobileNet top-four acceleration (old dev only)

Separate review-only candidate experiment: immutable generated-reference MobileNet body classifier ranks every supplied source body crop conditioned on a reviewed unique printed panel query; retain fixed K=4 and rerank with original immutable DINO. Full DINO every supplied crop comparator. Same old Janelle/Shaunz independently proposed source body sets, not new independent sources or model fit. Strict plausible body and broad distractor sensitivity same repeated sources, competitor completeness unverified. No association or canonical ID.

| Three old source scenes, each mode | Strict | Broad |
|---|---:|---:|
| Full DINO crops | 27 | 35 |
| Cascade DINO crops | 12 | 12 |
| Reviewed contextual/direct target retained in MobileNet top4 | 3/3 | 3/3 |
| Full DINO top3 suggestions retained | 7/9 | 5/9 |
| Full target local top3 | 3/3 | 3/3 |
| Cascade target local top3 | 3/3 | 3/3 |
| Full warm CPU p95 | 1405.28ms | 1779.21ms |
| Cascade warm CPU p95 | 482.22ms | 523.14ms |

All targets retained in these tiny old dev samples and cascade reduced compute substantially, but **other full-DINO top3 review candidates lost (2 strict, 4 broad)**. This does not preserve exact output; retain full DINO for prospective held-source diagnostics. Candidate-level acceleration only, no identity/association promotion, no thresholds tuned. Warm includes crop prep, model/classifier and rank, excludes initialization; n=3/source policy, variable cloud runtime, no full-game speed/accuracy. No source images, raw scores, model weights, labels or per-row outputs distributed.
