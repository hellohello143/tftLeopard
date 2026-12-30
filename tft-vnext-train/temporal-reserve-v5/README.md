# Reserve/base + OCR-outage backoff scheduler v5

**Generated dense sensor scheduling experiment, not real video/compute performance.** The previous adaptive token/scout scheduler lost against fixed5 at comparable modeled cost in both synthetic holdouts. It concentrated bursts on noisy cue/recognition instability and could sacrifice pre-transition support. This version tests a separately preregistered scheduler; previous measurements are development context only.

## Design

- reserve_sim.py regenerates original dense v4 source streams at **disjoint episode seed/index ranges**. Fresh mixed source families and new novel combined outage condition: multi-field human-visible OCR absence lasting 0.8–3.0s, plus misleading high scout hints during the failure. No real media. Gold unchanged by synthetic detector absence. Generated source/scout digests regenerated when corruption added.
- reserve_policy.py reserves actual present presentation samples on a 400ms baseline cadence; only considers extras at a midpoint ≥200ms after the last selected sample and ≥200ms before next base. This preserves pre-transition independent evidence and avoids 10fps correlated confirmation attempts. Credit accrues .45 recognition tokens per actual dense source sample with capacity three; no borrowing, so base has priority but defers to next actual PTS if credit insufficient after a source gap. One extra scout charge .05 modeled units/present frame, giving a near-fixed5 total modeled budget. No interpolated frames.
- Extra requests: current noisy scout threshold, prior selected credible candidate changes (raw score≥.82 and margin≥.16), or modest OCR absence recovery. Two consecutive selected high-missing-fraction observations trigger .9s **extra-only backoff**, baseline continues. Scene change resets backoff and continuity. Excess credit can idle-fill otherwise useful midpoints. Selection only sees current scout and feedback from already selected expensive packet, not unseen candidates or gold.
- Fixed5, previous adaptive5, reserve/backoff, reserve uniform no-scout control and fixed10 reference run on the same unseen source episodes and identical frozen gap-v2 / chain-v3 field thresholds, interval proposal rule and >=200ms event boundary spacing. All-relative costs include scout processing; actual model inference timing recorded separately. No calibration on tests.
- Development-only grid: scout threshold .55/.65/.75, missing-fraction backoff .35/.55, idle credit1.8/2.4. Select maximum predeclared sensor-supported transitions under fixed5 development modeled cost + 0.03 units/s, tie lower cost, conservative threshold. This objective is an engineering proxy and not event-prediction accuracy. New mixed and new novel outage tests remain held out until policy freeze. Goal ≥fixed5 event support and recall at comparable or lower modeled cost; report failure honestly.

## Reproduce

From this directory with predecessor synthetic source folders adjacent:

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1
python -B -m unittest -v test_reserve
python -B benchmark_reserve.py --base ../temporal-gap-v2/results/model.json \
 --field-model ../temporal-chain-v3/results/field-model.json \
 --event-model ../temporal-chain-v3/results/event-model.json \
 --prior-policy ../temporal-sampling-v4/results/scheduling-policy.json --out reproduce
```

Source views only select actual packet/PTS; no implied contiguous visibility between unsampled packets. Independent sensor-supported event diagnostic uses dense oracle visibility and old/new support **only in evaluation**, not schedule/model input. Candidate events remain interval proposals, and frozen verified event gate still refuses all. Actual game visibility/cut/layout/rights and OCR precision untested. Proposed high-resolution real-data evaluation settings are in REAL_PIPELINE_SETTINGS.md.

## Frozen evaluation

65 development episodes chose scout threshold .55, backoff missing fraction .55, idle credit 1.8. Development supported 228 transitions at 4.399 modeled units/s, versus fixed5 241 at 4.638 (slightly lower utility and lower cost). Threshold and policy froze before heldout test. End-to-end CPU1 experiment 219.8 seconds including scheduling grid, generation and all frozen-model scoring, not GPU/decode performance.

| Policy | Fresh mixed: cost units/s / supported changes / correct-dense field yield | Fresh novel outage: cost units/s / supported changes / correct-dense field yield |
|---|---:|---:|
| **Fixed5** | **4.805 / 359 / 27.32%** | **4.547 / 28 / 10.42%** |
| Prior adaptive5 | 4.873 / 338 / 24.51% | 4.729 / 24 / 9.60% |
| Reserve + backoff | 4.711 / 337 / 24.69% | 4.047 / 24 / 9.12% |
| Reserve uniform no scout | 4.307 / 340 / 24.05% | 4.061 / 26 / 8.97% |
| Fixed10 reference | 9.571 / 366 / 57.59% | 9.022 / 24 / 24.67% |

Mixed 55 fresh episodes, 19,800 actual dense frames, 78,218 human-visible field opportunities and 1,089 observable golden changes. Novel outage 50 new families, 18,000 frames, 50,398 visible fields, 924 changes. Counts include OCR-missing but human-visible fields, not only legible candidates.

Reserve + backoff lowered modeled cost vs fixed5 by 1.95% mixed and 10.99% novel, but supported change count fell by 22 (6.13%) and 4 (14.29%). Episode-paired 95% bootstrap support-fraction difference reserve minus fixed5: mixed [-3.11, -0.99] percentage points; novel [-1.10,+0.22] points. Correct/all dense visible fraction difference: mixed [-2.80,-2.45], novel [-1.51,-1.12] points. Thus field-utility loss is clear in these synthetic cohorts, and on mixed the event-support loss is also clear. **The goal of matching fixed5 sensor utility and event recall at equal/lower cost is not met.**

Reserve selected 8,757 packets mixed (4,999 base +3,758 extras; 481 backoff-blocked midpoint opportunities), 7,174 novel (4,595 base +2,579 extras; 1,712 backoff-blocked). Fixed5 selected 9,941 and 9,071; uniform reserve no scout selected 8,911 and 8,102. Cheap scout charged for all 19,800/18,000 source packets only on adaptive policies; uniform control has no scout charge. Hard credit bound and reserved base priority verified, with no fabricated PTS.

### Strict field accepted precision / sample-visible coverage

| Policy | Mixed | Novel outage |
|---|---:|---:|
| Fixed5 | 97.46% / 55.76% | 91.72% / 22.56% |
| Prior adaptive5 | 97.37% / 54.50% | 91.22% / 22.19% |
| Reserve + backoff | 97.25% / 55.10% | 91.52% / 23.05% |
| Uniform reserve | 97.23% / 54.87% | 91.87% / 21.69% |
| Fixed10 | 97.88% / 58.84% | 93.34% / 26.43% |

These selected-frame precision numbers alone conceal lower source-wide coverage. Every policy accepts zero ineligible or missing-candidate fields with exact generated visibility masks. No real-game reliability measured.

### Event proposals at common 200ms independent spacing

| Policy | Mixed matched/proposed; median confirmation | Novel matched/proposed; median confirmation |
|---|---:|---:|
| Fixed5 | 277/576 (48.09%); 500ms | 22/171 (12.87%); 600ms |
| Prior adaptive5 | 232/481 (48.23%); 600ms | 19/141 (13.48%); 700ms |
| Reserve + backoff | 252/532 (47.37%); 500ms | 19/161 (11.80%); 600ms |
| Uniform reserve | 250/501 (49.90%); 500ms | 23/145 (15.86%); 600ms |
| Fixed10 | 317/571 (55.52%); 400ms | 31/188 (16.49%); 400ms |

Raw proposal recall fixed5 vs reserve mixed 25.44% vs23.14%; novel2.38% vs2.06%. Uniform reserve no scout slightly improves novel matches by one (23 vs22), but support and field utility are lower, too small to claim superiority. Neither scout/adaptive policy improves fixed5 matched recall. Novel severe support remains low independent of compute. Higher fixed10 cadence can increase field utility and reduce latency at double modeled cost, but event accuracy still inadequate. Frozen event verifier refuses all; no factual event or action promotion. Some low-frequency proposal bracketing spans dense hidden intervals not selected; reported oracle audit counts, not claimed continuity.

**Recommendation:** retain fixed5 source-PTS baseline pending actual media profiling. Uniform no-scout reserve is a potential reduced-cost option when lower field utility is acceptable. Reserve+backoff saves computation but not enough to improve support/recall at current cheap scout cost. Stop claiming whole-frame adaptive optimization; next high-value experiment is separate per-ROI recognition budgets (stable HUD vs action-sensitive item/shop/board) and actual high-resolution sensor validation. See REAL_PIPELINE_SETTINGS.md for proposed, explicitly untested batch settings.

Artifacts: results/policy.json, results/benchmark.json, summary.json, source, tests and MANIFEST.sha256. No per-row inputs or private data.
