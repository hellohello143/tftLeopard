# Temporal chain / interval verification v3

**Generated structured sensor experiment only.** No game video, network download, real OCR labels, or actual player actions in this directory. Prior gap-v2 checkpoint remains immutable. The objective is causal candidate integrity when OCR packets become stale, high-confidence rank inversion persists near updates, and detector cue predictions conflict, while separately improving interval proposal eligibility and recall.

## Fixed design

plan.json defines model classes, new family sizes/seeds, field/event thresholds, item confirmation, candidate scope and independent test criteria before fit. Previous hard/severe results motivate design only; prior hard rows are not reused for training or evaluation. Newly held-out episode ranges 9100 and 9600 are distinct from all previous episodes and from pretraining format smoke samples.

- chain_simulate.py: original procedural sensor packets, with cached detector output repeated byte-identically while underlying synthetic human-visible value changes; near-transition rank inversion and persistent overconfidence; spurious/conflicting visible cue predictions; layered on OCR misses, overlay masks, camera cuts and PTS gaps. No pixel content. Gold separately generated/retained and never included in model inputs. New severe shift combines longer stale-cache and high-confidence misleading cue bursts with a stronger base corruption family.
- chain_model.py: freeze gap-v2 field classifier and append 18 causal support features. Current base probability/rank/margin, independently hashed past candidate support and disagreements, current duplicate status, last independent observation, candidate streak and current-visible continuity. No candidate outside the current list is ever emitted. For strict/high item candidates require two distinct currently visible support packets, without bridging missing or masked samples; a hard boundary clears all. state_confirmed stays false because evidence is still simulated candidate support, not factual proof. Multi-frame gate ablation calibrated separately without item confirmation.
- train_chain.py: train current candidate verifier and freeze strict (95% per field/domain), high (97.5%) and separately calibrated no-item-confirmation ablation. Event candidates use a **separate permissive score threshold 0.45 and margin 0.06** solely as inputs to the prior conservative two-independent-boundary interval consumer. The permissive pass never overwrites selective field outputs. It cannot bridge no-current-candidate, hidden, cut, phase or POV changes. An optional learned logistic event filter sees only evidence scores, chain counts, time brackets/delay, cue conflicts and field type. Event training/calibration families are disjoint from field training/calibration and fresh test. Strict event gate requires 90% accepted precision and minimum 30 exposures per calibration domain; if unattainable, abstain.
- Gold event denominator is all human-observable generated state changes. A separately named **sensor-supported** denominator requires two distinct contiguous present-candidate packets containing old value before the change and two containing new value within four samples after, same shot/phase/view and no PTS gap >1.5 seconds. This future-aware condition is **evaluation only**; it never enters model features or availability. Report both counts, precision/recall, confirmation latency and unsupported typed hypotheses.
- No action is ever confirmed: explicit cue can propose a type only, contradictory cues refuse. Event verifier score/retained indicate simulated hypothesis review preference, not factual proof. The model/inference must reject absent current candidate, physically hidden, unknown patch or foreign view.

## Reproduce

From this directory, with previous gap-v2 and temporal-filter public-safe module trees adjacent:

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1
python -B -m unittest -v test_chain
python -B train_chain.py --base ../temporal-gap-v2/results/model.json --out reproduce
python -B infer_chain.py --base ../temporal-gap-v2/results/model.json \
  --field-model results/field-model.json --event-model results/event-model.json \
  --input demo-sensor.jsonl --out demo-replay.jsonl
```

Training/checkpoint formats are portable JSON, no executable pickle. Label-free inference checks generated source SHA and exact base/field/event checkpoint digests; model output is synthetic candidate only. Feature extraction is chronological; vectorized scoring is per-row and cannot use future. Strict field outputs and permissive interval candidates remain separate in replay. True real-game visibility, pose, object identities and rights-cleared contemporary match gold are still required before any production label promotion.

## Frozen evaluation

CPU1 experiment finished in 211 seconds including regeneration, model fit, independent field and event calibrations, and locked evaluation. Current candidate tree fitted on **172,440 generated candidate rows, 340 training episodes**. Normal/robust event verifier trained on 238 / 344 independent interval proposals (105 / 138 exact generated matches); both failed their separately frozen 90% calibration gate with minimum 30 accepted and therefore refuse all events. All five field thresholds passed 95% and 97.5% calibration independently in each of three domains, before test.

### New held-out stale/cache/rank/cue families

Accepted precision / eligible field coverage:

| Policy | Mixed family, 75 episodes | Novel hard family, 85 episodes |
|---|---:|---:|
| Prior gap-v2 strict | 90.53% / 23.37% | 77.49% / 8.20% |
| Prior gap-v2 high | 91.58% / 11.83% | 82.68% / 3.57% |
| **Chain strict** | **96.02% / 27.99%** | **89.98% / 8.39%** |
| Chain high | 98.11% / 17.53% | 95.30% / 4.10% |
| Chain strict without item-confirmation gate | 95.83% / 29.05% | 89.91% / 9.03% |

Mixed strict: 6,725 correct / 7,004 accepted / 25,020 eligible, episode-bootstrap precision CI [95.33%,96.61%]. Novel hard strict: 1,293/1,437/17,123, CI [88.24%,91.61%]. Novel hard high: 669/702/17,123, CI [93.78%,96.75%]. Hard strict misses the 95% gate and high misses 97.5%; hard coverage is low. Stronger synthetic precision compared with the frozen previous model is a measured improvement, not real-game certification.

The current-visible independent item confirmation gate improves hard item precision: prior strict 249/316 (78.80%); chain strict without gate 318/343 (92.71%, 9.56% coverage); chain strict with gate 221/234 (94.44%, 6.52% coverage). On mixed item, gate yields 1,148/1,194 (96.15%, 23.34%) vs no-gate 1,388/1,458 (95.20%, 28.50%). Hard high item precision 117/120 (97.5%), only 3.34% coverage. Confirmation is still candidate support, not a verified game fact; the strict hard item gate remains below 95% test target.

All five policies accepted **zero of 34,657 ineligible fields**, and zero when current OCR candidate list was absent. That safety result assumes correct simulated mask and view metadata.

### Interval eligibility and latency

Mixed group had 1,607 human-observable generated state changes, but only 181 meet the fixed two-distinct-packet sensor-supported diagnostic. Hard group had 1,249 human-observable changes, only **6** sensor-supported.

| Mixed event selector | Matched / proposed | Precision | All-event recall | Sensor-supported recall | Median / p95 confirmation delay |
|---|---:|---:|---:|---:|---:|
| Prior gap-v2 strict field gate | 4 / 14 | 28.57% | 0.25% | 2.21% | 1275 / 1670 ms |
| Chain strict field gate | 16 / 20 | 80.00% | 1.00% | 8.29% | 1400 / 1950 ms |
| Permissive proposals (unverified) | 81 / 191 | 42.41% | 5.04% | 37.57% | 850 / 1550 ms |
| Explicit cue only (unverified) | 23 / 30 | 76.67% | 1.43% | 11.05% | 650 / 1515 ms |
| Normal or robust event verifier | 0 / 0 | — | 0% | 0% | — |

Latency is from generated true visible change timestamp to second distinct new boundary observation (matched events only), not CPU or video playback delay. On novel hard, strict field gates emitted zero events; permissive had 17 proposals / zero matches, cue-only 2 / zero. Both calibrated event policies correctly withheld all candidates. In mixed unfiltered proposals, 9/30 typed cause hypotheses unsupported; hard 2/2 unsupported. Therefore no action confirmation claims are allowed, ever. The stricter support requirement exposes an important sensor bottleneck: most true changes are not accompanied by sufficiently independent current candidates. More temporal modeling cannot manufacture those missing readings.

**Recommendation:** use the chain strict/high models only as experimental candidate-review re-rankers, not factual field/event labels. The chain features show valuable robustness under synthetic stale/cue shift; the event proposer remains a review aid without release threshold. Improve actual sensor cadence, text recognition, item/slot/scene evidence and independent real-vs-unknown annotations before trusting events.

## Artifacts

- results/field-model.json: small portable synthetic checkpoint, with exact base checkpoint hash, plan and train/cal source digests.
- results/event-model.json: portable interval verifier scores and explicitly unsupported policy gates.
- results/benchmark.json: aggregate counts per field, episode confidence intervals, both event recall denominators, proposal precision, typed errors and latency.
- demo-sensor.jsonl, demo-gold-separate.jsonl, demo-candidates.jsonl, demo-note.txt: procedurally generated training inspection example with two candidate intervals, no real source or external data, not a holdout.
- test-results.txt and MANIFEST.sha256: structural/artifact tests and verified checksums.
