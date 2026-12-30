# Per-ROI recognition budgeting v6

**Generated structured per-ROI sensor scheduling, not real gameplay recognition performance.** Earlier whole-frame adaptive schedulers lost against fixed5; independent ROI budgets can exploit measured crop-task cost and different field update cadences rather than treating every frame as the same compute workload. Keep fixed5 on actual recordings until a real permissioned independent benchmark verifies this alternative.

## Budget and design

- roi_sim.py simulates 17 independent original structured ROI streams on actual generated 10fps PTS: three stage/level/gold scalar HUD values, five shop card slots, three item slots, six unit placement/bench slots. Stage/level change slowly, gold varies frequently, shop refresh can change several slots, item/unit exchanges update separately; all labels generated independently of scheduling. Unit placement and shop are hidden during combat, phase/cut/scout/unknown-patch and mask reset. Novel field-dropout domain adds longer erroneous, stale/cached and missing candidate runs and group-correlated outages. No real pixels, game item/champion names, footage or actual actions. Final test families start at index100, separate from pretraining contract smoke.
- profile_costs.py measures warmed original generated unit 160×160 synthetic marker crop localizer and item single-hint candidate recognizer; reads existing public aggregate HUD and shop proxy timings. cost-profile.json explicitly records scopes and checkpoint digests. Cost weights in modeled CPU milliseconds per attempted prelocalized ROI: stage/level/gold .885 average each (from 2.656ms three native HUD crops), shop1.1 (documented precropped reference p95), item17.977 generated hint median, unit33.539 generated marker-crop median. Full-frame discovery separately ~262ms item and215ms entity median; do not divide by number of slots/assume actual catalog-ID latency. These heterogeneous observed prototype stage times are budget weights, not production measured wall latency.
- roi_schedule.py baseline fixed5 deposits exact cost of all currently visible ROI attempts each actual 200ms selected source tick. Alternatives accumulate only those causal budget deposits, cap credits, never borrow or know future visibility/cost. Static field rates favor cheap gold/shop updates and item evidence, sample slow stage/level less and costly units less. Adaptive priority additionally uses age since last actual attempt, previous selected score/margin uncertainty, credible previous selected candidate changes, and persistent missing backoff. It sees current upstream oracle mask metadata, not current unselected candidate values, and receives only selected recognition feedback. No cheap scout assumed here. No interpolated values or forward fills. Unselected ROI has **no observation**; missing selected candidate gets explicit abstention.
- roi_model.py one shared generated candidate verifier on current candidates, independent prior signal hashes, decayed agreement/disagreement, group and visibility context. Only current selected packet's present candidates may be emitted. Train with independent randomized per-ROI observation frequencies (not fitted to test scheduling policies), group calibrate independently, frozen strict/high thresholds. Models are portable JSON trees (no pickle).
- Field yield counts correct accepted readings divided by all dense visible ROI opportunities, including unsampled/missing. Selected coverage and accepted precision separately; group-level output prevents cheap HUD labels from hiding lost unit evidence. A shared interval consumer requires two distinct selected old/new boundary packets with at least200ms spacing, confirms neither event nor action. Event precision/recall, sensor-supported eligibility and latency reported on same gold independent changes; low-threshold interval pass is separate from strict field outputs and no factual promotion. Human-oracle simulated masks not real localization.
- plan.json predeclares cohorts, costs, threshold goals, rates and no test tuning. Same exact held-out episodes for fixed5/static/adaptive; independent novel group-dropout family at fresh seed indices. SET19_SOURCE_BATCH.md gives source-only practical batch/ROI configuration using public aggregates of current acquired static diagnostics; no private source images read or copied.

## Run

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1
python -B profile_costs.py
python -B -m unittest -v test_roi
python -B train_roi.py --out reproduce
```

Use the saved measured proxy profile for exact budgeting reproduction rather than rerunning timed measurements if matching frozen results. Scripts use adjacent Atlas synthetic models and timing aggregates; no external source retrieval. Candidate recognition costs are additive planning weights measured on different prototype stages; actual grouped board/item discovery and native capture/scout/decode cost may dominate. Do not claim actual CPU/GPU full-frame runtime or verified real field/event accuracy from generated results.

## Frozen results

CPU1 experiment took 157.8 seconds including fit, calibration, generation and all schedule comparisons. Current-candidate portable tree fitted on 222,874 generated candidates from 80 independent random-schedule families; all six field groups meet 95% and 97.5% thresholds on independent calibration (minimum support >100). Final tests at disjoint episode indices100+ were not used to tune scheduling or thresholds. Budget matching uses original measured crop proxy weights; full grouped discovery/decode/scene cost excluded.

### Field utility and precision

| Policy | Mixed cost / precision / correct-dense yield | Novel field-dropout cost / precision / correct-dense yield |
|---|---:|---:|
| Fixed5 | 100% / 94.94% / 35.35% | 100% / 62.67% / 15.30% |
| Static field rates | 99.09% / 95.11% / 43.48% | 99.21% / 65.19% / 18.58% |
| **Adaptive per-ROI priority** | **99.40% / 95.19% / 43.97%** | **95.99% / 65.81% / 19.04%** |

Mixed fresh holdout: 50 families, 154,962 dense human-visible field opportunities. Fixed5 strict 54,774 correct /57,692 accepted vs adaptive 68,139/71,584; adaptive precision bootstrap CI 94.91–95.47%, dense correct yield CI43.46–44.43%. This is +8.62 percentage point aggregate field utility at lower modeled cost, and high threshold yields39.09% vs fixed5 31.03% dense correct. Novel field-dropout (45 families, 93,011 dense visible): adaptive 17,712/26,914 vs fixed5 14,235/22,716; precision CI64.79–66.75%, correct yield CI18.38–19.73%. Novel strict misses95% catastrophically, high only73.33% (fixed5 69.83%); even if utility improves, **none is reliable under novel field dropout**. Zero unsafe ineligible or absent-current candidate emissions across all policies. Cumulative budget is checked on every source tick; test proves no borrowing. Selected-visible denominators are not total source utility.

### Critical group tradeoffs

Correct accepted / all dense visible field opportunities, strict:

| Group | Mixed fixed5 | Mixed static | Mixed adaptive | Novel fixed5 | Novel adaptive |
|---|---:|---:|---:|---:|---:|
| Stage | 38.39% | 16.93% | 18.9% | 21.1% | 12.8% |
| Level | 37.00% | 16.2% | 17.9% | 20.1% | 12.1% |
| Gold | 31.45% | 65.72% | 65.4% | 16.5% | 34.3% |
| Shop | 36.27% | 72.18% | 71.4% | 15.8% | 29.6% |
| Item | 33.46% | 44.19% | 43.1% | 12.1% | 16.0% |
| Unit placement/bench | 36.11% | 29.01% | 31.5% | 14.1% | 12.6% |

Aggregate utility improves mainly because cheaper gold/shop/slot recognition runs more frequently and costly unit localization plus slow anchors run less. Adaptive modestly recovers stage/level/unit utility vs static while retaining much of cheap-field benefit. Mixed stage/level accepted precision also degrades below95% with less frequent sampling. Therefore a downstream agent needing balanced unit/anchor histories must not choose policy solely on aggregate answer count.

### Sampled interval candidates, not actions

| Split/policy | Permissive exact matched / proposed | All gold recall | Sensor-supported gold | Median confirmation latency |
|---|---:|---:|---:|---:|
| Mixed fixed5 | 313 / 648 (48.30%) | 19.82% | 509/1,579 | 600ms |
| Mixed static | 347 / 642 (54.05%) | 21.98% | 460/1,579 | 500ms |
| Mixed adaptive | 353 / 651 (54.22%) | 22.36% | 459/1,579 | 500ms |
| Novel fixed5 | 19 / 480 (3.96%) | 2.03% | 30/934 | 400ms |
| Novel static | 17 / 356 (4.78%) | 1.82% | 27/934 | 400ms |
| Novel adaptive | 17 / 376 (4.52%) | 1.82% | 26/934 | 400ms |

Strict mixed field-gate intervals: fixed5 286/552, adaptive333/558. Event sensor-supported denominator declines under per-ROI policy because cheap high-rate ROI groups trade away costly/slow fields and independent old/new boundary support. Mixed permissive matched transitions by group fixed5→adaptive: stage20→13, level18→14, gold61→79, shop114→154, item65→66, unit35→27. Novel mixed-label recall remains poor for every policy and no event is confirmed. No causal action or real state fact is generated.

**Recommendation:** per-ROI budgeting is a more promising data-utility optimization than whole-frame scout scheduling when tasks are prelocalized and cheap HUD/shop readings matter, but the aggregate gain trades off unit/stage/level evidence and severe-domain accuracy. Maintain fixed5 baseline for actual Set19 and validate grouped detector costs, masks and per-field quality on current original footage. Do not use generated weights for real identity/state/event promotion. Source-only practical high-resolution still/VOD configuration is in SET19_SOURCE_BATCH.md.

Model and aggregate artifacts: results/model.json, results/benchmark.json, cost-profile.json, summary.json, test-results.txt, MANIFEST.sha256. All source/model/data here are generated code/checkpoints/aggregates; no private real images, raw source labels or row-level external content.
