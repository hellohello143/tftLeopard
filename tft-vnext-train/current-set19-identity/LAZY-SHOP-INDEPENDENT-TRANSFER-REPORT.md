# Fresh independent native low-resolution transfer

Frozen lazy evaluator compared original art/icon/price baseline, small-raster adapted branch, lazy identity-only branch, and lazy all-prices branch on five new native 640×360 source videos from two independent creator groups, exact earlier source hashes excluded. Two reviewers agreed all 25 slot statuses: 16 readable names/prices, four true-empty slots, five sell-panel hidden slots. No model, threshold, candidate ordering, or crop rule adjusted after freeze. No exact source capture build or game ID established. These are review candidate metrics, not trusted board or owned-unit accuracy.

| Measure | Old baseline | Adapted | Lazy identity-only | Lazy all-prices |
|---|---:|---:|---:|---:|
| Correct names | 13/16 | 15/16 | **15/16** | 15/16 |
| Wrong names | 0 | 0 | 0 | 0 |
| Names withheld | 3 | 1 | 1 | 1 |
| False name on true empty | 0/4 | 0/4 | 0/4 | 0/4 |
| Name candidate on hidden sell panel | 0/5 | 0/5 | 0/5 | 0/5 |
| Price correct | 10/16 | 8/16 | 0/16 | 8/16 |
| Price wrong | 0 | 0 | 0 | 0 |
| Price withheld | 6/16 | 8/16 | 16/16 | 8/16 |
| Warm frame p95 | 28.88ms | 124.50ms | **7.50ms** | 124.37ms |

The lazy branch preserves adapted identity and geometry exactly on this genuinely unseen source set, and all-prices preserves exact price output. Identity-only attempted **0/20** localized slot prices, explicitly marking skipped prices as not attempted. None of the 16 known-price opportunities were emitted; price coverage not improved by this mode. Four visible shops yielded standard-profile candidates, hidden sell-panel no candidates. Lazy ID-only was about 16.6× faster than adapted and 3.85× faster than baseline on these five warm frame timings, small sample and shared-compute variation. 15/16 = 93.75% candidate correctness over named opportunities, not 95% verified match accuracy, no trusted identity assignment. No source imagery or individual source labels exported.

## Panel and body recognition diagnostics, not part of shop score

A distinct panel-only 50×50 ROI with directly printed name, no unique selected-body association: original frozen official-art matcher ranked target fourth of 94; frozen threshold abstained. No owner, linked body, exact patch, price or timeline inferred. `PUBLIC-FRESH-SELECTED-PANEL-PORTRAIT-AGGREGATE.json`.

Two new card-associated native body crops from distinct stills by one creator were independently read at the detail panel, then second reviewer visually corroborated the first reviewer's highlight location after disclosure; not blind independent geometry recognition. The original frozen DINO ranked one target first, other 38th of 94; top1/top3/top10 1/2, no trusted identity. `PUBLIC-FRESH-JANELLE-CARD-BODIES-SUMMARY.json` contains aggregate-only ranks and no per-source rows. No source media, game art, real-derived weights or source-local annotations included. Full-board recognition remains unvalidated.
