# Adaptive causal recognition scheduling v4

**Dense procedural synthetic sensor scheduling, not real video performance.** The motivation is the chain-v3 event bottleneck: the newest severe simulated family had only 6/1,249 human-observable changes with enough distinct current-candidate evidence for event confirmation. More aggressive event inference cannot manufacture missing sensor readings. This experiment varies recognition cadence and scheduling while holding the gap-v2 base and chain-v3 current candidate/event models and all thresholds fixed.

## Design

- dense_simulate.py creates original generated 10fps source packet sequences (100ms presentation spacing plus actual source timestamp discontinuities), independent hidden gold state, and correlated OCR miss/cache/wrong-read/overlay bursts. Camera cuts, scout/replay/unknown views, unknown patch, phase transitions, and field masks occur in source time. True changes occur irrespective of any sampling policy. Repeated stale detector packets retain exactly the same generated signal hash; time and packet identity are separate. No real RGB pixels or video.
- Separate cheap scout records at actual source PTS expose only noisy visual-change score, cut hint and quality hint. They do **not** expose actual recognized candidates, changed field, values, or game gold. Proxy noise/missed cues and false triggers worsen independently in novel shift. This represents a hypothetical cheap scene/delta detector, not measured real CV performance.
- schedule.py implements fixed 2/5/10fps and token-budgeted adaptive recognition. The adaptive decision sees only the current cheap scout plus prior selected expensive recognition feedback. A recognition callback is called only after selection. Baseline 2fps, burst 10fps after strong change hint, recovery 5fps on low confidence/missing detector or observed (possibly wrong) changes. Nominal cost budgets 3.5 and 5 recognition-equivalent units/s. An assumed expensive recognition costs 1 unit and one dense cheap scout costs .05 unit; **not actual GPU cost**. Sensitivity .01/.05/.10 separately reported. Fixed policies cost one unit per sampled packet, no scout charge. Token bucket capacity three; actual source gaps accepted, no synthesized frames.
- Dev-only grid of scout thresholds .50/.60/.70/.80, maximize predeclared independent sensor-supported event count with tie lower cost and higher threshold. Frozen before newly held-out mixed and novel-correlated-outage/cut tests. No model, field, event or probability threshold changes. Source SHA identity remains the original dense packet sequence; sample stream is a view of actual selected source packets, not a new source hash. No guessed unseen values.
- Strict and high current field scoring uses frozen chain-v3 policy. Permissive interval proposal stage is separate from strict field values. A common 200ms minimum independent confirmation spacing is applied for guarded event paths; raw unguarded event proposals also measured. Hard resets and visible no-candidate clear evidence. Verified action/event outputs remain blocked by unsupported frozen event gate. All intervals are candidate brackets between sampled evidence only; no assertion of continuous visibility in unsampled time.
- Evaluation: precision among accepted sampled fields, coverage among sampled human-visible fields and correct readings as a fraction of **all dense human-visible fields**. Event precision/recall and latency against independent dense gold events; diagnostic sensor-supported event denominator uses two distinct present packet supports each side at >=200ms, with actual continuous source visibility. Future packet membership is evaluated only against gold, never used for scheduling, ranking or availability. Hidden crossings inside unsampled brackets audited separately, not promoted. CPU wall time recorded independently of assumed compute units.

## Reproduce

From this directory, with prior synthetic source/checkpoint folders adjacent:

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1
python -B -m unittest -v test_sampling
python -B benchmark_sampling.py --base ../temporal-gap-v2/results/model.json \
  --field-model ../temporal-chain-v3/results/field-model.json \
  --event-model ../temporal-chain-v3/results/event-model.json --out reproduce
```

Frozen checkpointer hashes are verified before running. Policies share identical held-out episodes and differ only in selected source packets and explicitly charged scout processing. Dense input is validated against original generated source digest. Test suite ensures exact fixed cadence on regular actual PTS, no interpolating gaps, no callback for unsampled expensive packet, mutating unsampled values cannot change decisions, prefix schedule invariance, token budgeting, and separation of current-visible state vs event spacing. No genuine game footage, real player labels, rights claims, or actual frame/compute speed benchmark. The frozen candidate model was trained on sparse structured samples, so higher cadence may shift confidence/false correlations; report those observed effects rather than assume denser ALWAYS better.

## Frozen measurements

Dev threshold selection on 35 independent generated episodes (714 human-observable changes) chose .80 for 3.5-unit and .50 for 5-unit adaptive scheduler. The lower budget tied across all tested thresholds (132 sensor-supported transitions) and chose the marginally cheaper/highest threshold. At 5-unit budget .50 supported 188 vs186–187 for alternatives. Choice fixed before test. Runtime 155.3 seconds CPU1 including generation, dev and all five policy evaluations; not a decode/GPU performance result.

### Genuine empirical schedule comparisons in generated streams

| Policy | Mixed: cost units/s / supported events / correct-dense field yield | Novel shift: cost units/s / supported events / correct-dense field yield |
|---|---:|---:|
| Fixed 2fps | 1.934 / 151 / 7.96% | 1.836 / 7 / 3.31% |
| **Fixed 5fps** | **4.770 / 360 / 26.74%** | **4.490 / 42 / 14.38%** |
| Fixed 10fps | 9.501 / 346 / 56.09% | 8.899 / 39 / 32.86% |
| Adaptive 3.5 units (actual recognition 2.954 / 2.892 fps) | 3.429 / 229 / 14.80% | 3.337 / 16 / 7.57% |
| Adaptive 5 units (actual recognition 4.383 / 4.235 fps) | 4.858 / 322 / 24.20% | 4.680 / 37 / 13.25% |

Mixed source 55 episodes, 19,800 actual generated samples, 77,719 dense human-visible fields, 1,191 gold changes. Novel unseen 50 episodes, 18,000 actual samples, 52,169 human-visible fields, 973 gold changes. Field yield is strict chain candidate correct / all dense human-visible fields; skipped/missed/unaccepted fields do not become labels.

| Strict field policy precision / coverage among **selected** human-visible fields | Mixed | Novel |
|---|---:|---:|
| Fixed 2 | 96.03% / 40.58% | 87.36% / 18.33% |
| Fixed 5 | 97.25% / 54.76% | 91.24% / 31.19% |
| Fixed 10 | 97.79% / 57.36% | 93.39% / 35.19% |
| Adaptive 3.5 | 96.66% / 48.78% | 89.23% / 25.75% |
| Adaptive 5 | 97.07% / 53.53% | 91.10% / 30.51% |

The frozen high gate at novel fixed10 gives 97.31% accepted precision and 22.89% correct-dense yield. Still misses its 97.5% target; strict novel misses 95% at all schedules. Detailed counts, episode bootstrap intervals, actual sample counts, scout charge sensitivity and CPU wall time by policy in benchmark.json. Zero accepted ineligible or absent-current candidate outputs by any schedule under simulated oracle view/visibility masks.

### Event utility and confirmation timing (permissive proposals with common 200ms guard)

| Policy | Mixed matched/proposed; median delay | Novel matched/proposed; median delay |
|---|---:|---:|
| Fixed 2 | 69/175 (39.43%); 1100ms | 6/35 (17.14%); 1200ms |
| Fixed 5 | 240/568 (42.25%); 500ms | 40/283 (14.13%); 700ms |
| Fixed 10 | 302/606 (49.83%); 400ms | 41/284 (14.44%); 400ms |
| Adaptive 3.5 | 138/334 (41.32%); 900ms | 13/113 (11.50%); 800ms |
| Adaptive 5 | 217/519 (41.81%); 500ms | 23/234 (9.83%); 600ms |

Recall among all human-observable gold changes mixed fixed2/5/10 is 5.79%/20.15%/25.36%; novel is 0.62%/4.11%/4.21%. Higher cadence helps field coverage substantially and reduces latency. In novel shift, doubling approximate fixed5 cost to fixed10 produces only one additional matched spaced interval. Sensor-supported diagnostic is not monotonic because denser recognition exposes more intervening wrong or missing packets which break the prescribed continuous-support chain. The lower denominator at 10fps is not a claim that its additional packets are bad by definition; report matched events and real cost separately.

At dense10 the unguarded stream yields 416/966 mixed and 60/605 novel matches; spacing guard improves precision (mixed 43.06% to 49.83%, novel 9.92% to 14.44%) at lower recall and later confirmation. Mixed dense10 cue-only intervals reach 93/103 (90.29%) but novel cue-only only 9/16 (56.25%), and neither is a frozen verified gate. On lower cadences, some candidate brackets cross physically hidden intervals in unsampled dense truth (e.g. fixed5 mixed 9/568, novel 19/283; adaptive5 8/519 and 10/234). Those brackets are explicitly sampled-evidence-only candidates, **not continuous visibility claims**. Every verified event policy still emits zero; no action confirmed. The existing model did not pass independent event calibration.

### Recommendation / failure

The current adaptive scheduling strategy **does not beat fixed5 at comparable assumed cost**; fixed5 finds more useful readings and events for less modeled cost in both new holdouts. Do not market an adaptive win. Fixed5 is a good default baseline for later real profiling; fixed10 may justify its cost for improved field coverage and lower latency, much less so for novel-event recall. Relative cost assumptions need profiling on actual rights-cleared media/compute before operational recommendations.

The cheap scout is noisy and feedback bursts can spend budget on already-corrupted detector output or low-confidence misses. A subsequent preregistered development/version could reserve baseline sampling capacity for old-state evidence, target 5fps independent boundary cadence and back off on persistent outages; it must use fresh families, not optimize these observed tests. Until real low-level OCR/visibility/cue quality improves, denser scheduling cannot turn persistent, unidentifiable sensor failures into ground-truth decisions.

## Files

- results/scheduling-policy.json: dev-only chosen thresholds, plan/source/previous model hashes, relative cost assumptions and dev grid.
- results/benchmark.json: all aggregate mixed/novel test metrics, fields/cost/event counts, latency, bootstrap intervals, hidden bracket diagnostics; no dense rows.
- summary.json: concise frozen comparison.
- test-results.txt and MANIFEST.sha256: contract checks and checksum validation.
