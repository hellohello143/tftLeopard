# Lightweight palette/shape nearest-reference retrieval (old dev only)

Training-free, distinct from DINO/MobileNet inference. Uses existing immutable generated-reference gallery 1042 descriptors /94 classes; native reviewed crop through existing 40×40 square preparation and non-oracle foreground-weighted HSV/color/4×4 occupancy/local palette descriptor. Not a true segmentation silhouette, no game-pixel training. For each source crop, cosine nearest descriptor max per class; same target-conditioned rank order with literal unique panel reference query as a query, not proof. Fixed top-four retention diagnostic, no acceptance threshold or canonical association.

Old actual Janelle/Shaunz previously used competitor sources only (3 scenes/2 creators, strict 27 and broad 35 proposals), not independent new footage. Target local top1 2/3 strict and1/3 broad, top3/top4 3/3 in both, target global top3 0/3. Warm entire-frame crop/descriptor/NN p95 20.65ms strict and35.76ms broad. Previous full DINO same old source mode timed separately around 1405/1779ms, substantial cost difference on this tiny dev workload, not controlled guarantee or real-time claim. Full target-conditioned DINO local top3 also 3/3 and old MobileNet filter preserved targets while dropping some full-DINO alternatives. Cheap palette candidate may be useful human-review prioritization; no proof of candidate completeness, trusted association, full-board identity or new-source transfer. No promotion. Local game reference descriptor bank is private; only code/aggregate supplied.

## Prospective, independent contextual Amo/Kona sources

Two new native 1280 source stills, two creator groups, distinct from all old dev / Vakio source hashes. Two separate human reviews found plausible contextual ring subjects with a separate cyan pointer-hover body; marker mechanism remained uncertain. **Contextual targets only, not verified selected body identities.** Separate source-only competitor list had 7 plausible field candidates each, broad adds 5 and 2 bench extras (14 strict /21 broad). Every native crop hash and exact target overlap map frozen before scoring; candidate inventory incomplete and no item cue. Unchanged reference gallery and descriptor; no tuning.

| Metric | Strict | Broad |
|---|---:|---:|
| Contextual target local top 1 | 2/2 | 1/2 |
| Contextual target local top 3 | 2/2 | 2/2 |
| Target global top 3 | 0/2 | 0/2 |
| Warm CPU crop + descriptor + nearest-rank p95 | 12.56 ms | 17.68 ms |

Frozen full DINO same-source strict/local top1 1/2, broad 0/2; top3 2/2 both; global top3 1/2 both, full-frame p95 1284.76ms. Palette broad-path arithmetic ~72.7x shorter than that full-frame DINO run, not a controlled throughput claim. Candidate ranks support fast human-review priority only; they do not establish direct selection, body identity, complete proposals, automatic localization or actual gameplay accuracy. Source rows/private reference descriptors withheld. Aggregate: PUBLIC-PANEL-BODY-PALETTE-FRESH-AMO-KONA-AGGREGATE.json.
