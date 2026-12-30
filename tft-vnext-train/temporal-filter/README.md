# Causal temporal evidence prototype — generated sensor packets

**Not a game observer, not a trained vision backbone and not a TFT accuracy benchmark.** This folder works with original synthetic structured sensor packets only. No game video was downloaded, no genuine pixel crops or Riot assets were used, and no labels from historical real stills entered training. The simulation deliberately separates detector predictions from gold. The authoritative existing v0.1 evidence DB and registry are unchanged. The next required experiment is a rights-cleared contemporary complete recording and independently annotated real candidate outputs.

## Run / reproduce

Python 3.10+, numpy, scikit-learn (measured runtime Python 3.12, sklearn 1.8.0; see model metadata). The default inference consumer and generated fixture loader use the standard library; optional interval-verifier attachment loads its training module; training/evaluation uses numpy/sklearn. JSON model coefficients/tree nodes are data only, no executable pickle.

```sh
cd temporal-filter
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1
python -B -m unittest -v test_temporal test_artifacts
python -B simulate.py --out local-fixtures --n 1 --steps 38
python -B train_robust.py --out reproduce-base
python -B infer.py --input fixtures/test.jsonl --model final-results/model.json --out local-candidates.jsonl
python -B event_verifier.py --base final-results/model.json --out reproduce-event
python -B train_rich.py --base final-results/model.json --out reproduce-rich
python -B event_verifier.py --base rich-results/model.json --base-model-name rich_gbm_causal_balanced --fresh-rich-cohort --out reproduce-rich-event
python -B score_audit.py --model final-results/model.json --out local-risk-curves.json
```

The file hashes record *generated sensor packet bytes* rather than RGB/video bytes. File-level input verification recomputes the SHA-256 of the canonical ordered packet list excluding its added grant and source pointers. Cue and ROI-signal digests are verified per frame. A separate label-free JSONL stream is consumed by infer.py; passing a gold-bearing episode to this CLI is rejected. Stream source/PTS are linked to outputs; historical evidence is causal only up to the current presentation timestamp. Actual processing latency must be added for real media. `causal_synthetic_candidate` is a claim tier strictly below verified observed facts. No retrospective mode is implemented or mixed into these results.

### What was built

- Candidate classifiers: raw top-1, learned independent-frame logistic, causal logistic. Explicit past support with 900 ms exponential decay, 2,500 ms maximum history, rank, margin, quality, weighted agreement/disagreement and recent evidence. Model selects from **current candidate list only**, never inserts a stale hidden value. PTS, cut, shot, view/subject, patch, phase changes, >1,500 ms gaps and visibility masks reset state. Byte-identical generated signal hashes do not get multiple votes, even after the short history expires.
- A second robust logistic variant trains against the shifted synthetic corruption process. It must meet a pre-selected 95% accepted-precision target on both independent calibration cohorts, per field and minimum 100 accepted each. Failed fields abstain completely. Raw gated comparator follows same rule on ordinary calibration; its scores cannot meet target and it abstains throughout. Raw top1 is unconditional baseline.
- Event consumer requires two distinct independently identified accepted packets for old/new values, same source/view/phase/continuity, visible candidate support and a narrow time bracket. It attaches four boundary pointers and the union of supporting observations, exact PTS, source/ROI signal hash and availability. Only an explicit candidate action cue can provide a typed *hypothesis*, and contradictory cues prevent one. Every emitted cause has `action_confirmed=false`, even when the simulator's independent label agrees. No silent inference of buys/equips from a delta, and no duplicate credits at scoring. Event verifier is optional post-filter; its independent evaluation is below.
- Third nonlinear experiment: richer visibility age, scene age, moving score mean/std, change fraction, same-top streak, recent disagreement, visibility across fields and current observed-cue features; HistGradientBoosting with portable JSON scorer, explicit fixed tree configuration and independent new episode families. Rich calibration uses three separate domains, with 95% strict and 90% explicitly lower precision targets. Both gates choose parameters without evaluation labels.

## Frozen measurements (synthetic only)

### Stage 1 historical diagnostic

`initial-results/` records pre-hardening initial diagnostic. It is retained for provenance and not represented as the final rerun. Training 130 independent generated episodes; calibration 44; then 60 normal and 50 shifted holdout. On 24,967 visible generated fields, independent learned frame 4,759/5,010 correct (95.0% precision, 20.1% coverage), temporal 15,326/16,316 (93.9%, 65.4%). Shifted temporal precision fell to 70.1%. This motivated the separate robust experiment; no post-hoc tuning was evaluated on that same test as an untouched result.

### Stage 2 frozen fresh normal, shifted and severe tests

`final-results/model.json`, `final-results/benchmark.json`. Standard logistic train 130 episodes, shifted robust train 240 episodes (130 normal + 110 shift); normal calibration 44, shifted 48. Fresh normal 72, fresh shifted 62, novel severe 40 independently seeded episode families, 96 sampled presentation frames each. Gold and sensor streams separate.

| Policy | Fresh normal precision / coverage | Fresh shifted precision / coverage | Novel severe precision / coverage |
|---|---:|---:|---:|
| Raw top1 | 74.25% / 100% | 43.73% / 100% | 28.17% / 100% |
| Raw score-gated | — / 0% | — / 0% | — / 0% |
| Learned frame | 94.72% / 20.76% | 81.02% / 13.11% | 67.21% / 10.56% |
| Causal temporal | 94.27% / 66.33% | 68.29% / 54.85% | 47.35% / 56.98% |
| Robust frame | 96.46% / 1.32% | 92.59% / 0.66% | 77.94% / 0.44% |
| Robust causal | 99.52% / 2.77% | 95.10% / 1.76% | 86.49% / 1.66% |

Coverage denominators = 29,992, 24,429, 15,626 visible fields respectively. Counts and 95% episode-group bootstrap intervals available in report, not independent-frame confidence intervals. The ordinary temporal model produced 18,756 correct answers vs 5,898 independent on the fresh normal cohort; accepted-error counts 1,139 vs 329. It increases coverage, but amplifies correlated systematic mistakes under shift. The strict robust model protects precision on known shifts by abstaining >97% and **still fails novel severe**. It is not a release-ready model. Zero masked/nonown outputs were accepted across 13,473 ineligible fields for every policy (given *correct input masks*; actual scene detection is untested).

Fresh normal temporal event proposals: 248 matches of 387 candidates, 1,793 observable generated true changes (64.1% precision, 13.8% recall). 103 cue-backed typed hypotheses, 8 unsupported. A naïve diagnostic baseline assigning causes to every accepted state delta had 306 unsupported causes of 387. The typed output is never a confirmed action. OOD event results are much worse, and strict robust policy rarely emits events.

### Stage 3 optional interval verifier (fresh separate families)

`event-results/event-model.json`, `event-results/event-benchmark.json`. Training 130 ordinary and 110 shifted new families; calibration new 60+60; heldout new 75 normal, 65 shifted, 40 severe. The learned verifier sees only past/current evidence, boundary confidence/margins, timing, and visible action-cue suggestions. Normal verifier calibrated for 90% candidate precision and minimum 35 accepted, robust verifier requires 90% each calibration domain.

| Event selector | Normal precision / recall | Shift precision / recall | Severe precision / recall |
|---|---:|---:|---:|
| All interval candidates | 62.89% / 12.88% | 17.65% / 3.62% | 6.41% / 1.34% |
| Explicit high-confidence cue only | 88.89% / 4.64% | 48.28% / 0.73% | 25.00% / 0.27% |
| Learned verifier | 86.27% / 9.29% | 54.55% / 1.89% | 19.05% / 0.36% |
| Robust verifier | — / 0% | — / 0% | — / 0% |

Normal learned filter kept 176/204 matching candidates vs cue-only 88/99. It recovers more true changes than cue-only but misses the 90% target; robust verifier failed calibration and abstained entirely. This is valuable failure evidence. It does not establish an action model.

### Stage 4 rich nonlinear causal model (frozen new split)

`rich-results/model.json`, `rich-results/benchmark.json`. Fixed 85-iteration tree classifier fit independently for frame/causal on 305,262 candidate rows; 380 generated train families (130 original normal + 110 shifted + 140 mixed styles), three separate calibration cohorts (44 normal, 55 mixed, 55 shifted-mixed). Fresh 75 normal, 65 mixed-shift and 45 *novel severe* families; the severe scenario has independently seeded additional overconfidence, false recognition runs, visibility loss and tempo corruption not present in the rich training/calibration regime. Current simulated cues and exact masks are permitted inputs, not real detector results.

| Policy | Fresh normal precision / coverage | Fresh shifted precision / coverage | Novel severe precision / coverage |
|---|---:|---:|---:|
| Raw top1 | 73.68% / 100% | 50.28% / 100% | 20.27% / 100% |
| Original learned frame | 95.19% / 19.68% | 85.84% / 14.87% | 55.48% / 8.87% |
| Original temporal logistic | 94.33% / 64.98% | 76.50% / 55.02% | 37.27% / 52.78% |
| Robust temporal logistic | 100% / 2.52% | 95.78% / 1.89% | 72.12% / 1.93% |
| Rich tree frame strict | 97.86% / 3.61% | 95.88% / 2.22% | 87.41% / 0.84% |
| **Rich tree causal strict** | **97.96% / 40.65%** | **95.82% / 32.87%** | **94.20% / 23.39%** |
| Rich tree causal balanced (90% cal target) | 95.95% / 64.72% | 90.68% / 54.10% | 85.92% / 40.49% |

Strict causal exact counts: normal 12,364 correct / 12,621 accepted / 31,050 eligible; shifted 7,911 / 8,256 / 25,120; severe 3,558 / 3,777 / 16,151. Episode-group 95% precision bootstrap intervals: normal [97.65%,98.27%], shifted [95.23%,96.40%], novel severe [93.43%,95.02%]. All 16,479 ineligible fields in the three cohorts stayed blocked under all policies given correct simulated masks. The prior robust normal 784/784 result has degenerate bootstrap uncertainty, not proof of 100% expected accuracy.

Compared with strict linear, rich strict gains substantial coverage at comparable precision on ordinary/mixed cases, and much better severe stress performance. **Novel severe still misses the prespecified 95% precision gate; the balanced policy is explicitly lower safety and fails 90% on severe.** No policy can certify real TFT. Rich strict delta proposals matched 59/69 normal (18 cue-backed types, zero unsupported), 25/39 shifted (13 typed, three unsupported), 3/6 severe (one typed, one unsupported). Rich balanced matched 256/331 normal, 100/164 shifted, 26/43 severe. Gold event denominators 1,903 / 1,928 / 1,454; event recall is still low. Stronger state recognition is not a reliable action observer.

### Stage 5 interval verifier on richer causal candidates

`rich-event-results/event-model.json` and `event-benchmark.json`; the base is the rich **balanced** candidate policy only. Refit verifier using the prior event training/calibration families (no test labels), then test on new 75 ordinary, 65 mixed-shift, 40 novel severe families. The standard verifier never claims confirmed causes. Same 90% point target on calibration; robust selector requires it independently in normal and shift domains.

| Selector | New normal precision / recall | Mixed-shift precision / recall | Novel severe precision / recall |
|---|---:|---:|---:|
| All rich intervals | 74.10% / 13.02% | 64.13% / 6.08% | 58.49% / 2.32% |
| Explicit cue only | 87.18% / 5.40% | 88.24% / 2.32% | 100% / 0.37% (5/5) |
| Learned interval verifier | 84.77% / 10.91% | 85.44% / 4.53% | 87.50% / 1.05% (14/16) |
| Robust interval verifier | — / 0% | — / 0% | — / 0% |

Learned filter selected 206/243, 88/103, 14/16 matched candidates respectively; it materially improves shifted and novel-severe precision over unfiltered rich intervals and recovers more events than cue-only, but **still misses the 90% target** and severe count is tiny. Robust event gate does not meet calibration support/precision and refuses all. Use only for review prioritization; not a validated temporal action model. The inference CLI can attach verifier score and candidate retention flag (`--event-model rich-event-results/event-model.json --model-name rich_gbm_causal_balanced`); it checks the exact base checkpoint SHA and alias, preserves the raw candidate and never sets action-confirmed true.

### Deployment conclusion

Do not promote these results to current-game labels. Keep the causal/provenance, duplicate, unknown and event-bracket consumer as tested software, stage candidates locally and use the models only as experiments. Domain shift with consistent high-confidence wrong readings can be information-theoretically ambiguous, so temporal consistency is not evidence of correctness. The real detector must retain unknowns, improve actual visual recognition, identify supported patch/layout/sensor regimes and be independently validated under correct and erroneous visibility masks. No genuine game videos, actual player identities, real game events, or copyrighted assets in this folder. Any real-media adapter must preserve registry rights and evidence gates separately.

## Files

- `simulate.py`: deterministic generator and seeds; labels emitted separately.
- `temporal.py`: causal feature stream, candidate observer, evidence validation, event proposer.
- `infer.py`: hash-verifying, label-free input replay CLI. 
- `train_benchmark.py`: original two-classifier experimental procedure, updated to harden validation. `initial-results` is historical pre-hardening output.
- `train_robust.py`: frozen stage-2 procedure.
- `event_verifier.py`: optional interval verifier; no causal claim promotion.
- `train_rich.py`: nonlinear experimental variant and new corruption regimes.
- `score_audit.py`: descriptive fixed-threshold risk curves and calibration checks, not policy re-selection.
- `fixtures/`: tiny generated sample sensor/gold pairs only; full studies regenerate independently using split seeds.
- `demo/`: deliberately selected generated training episode showing two candidate intervals, not a holdout. `sample-rich-candidates.jsonl`: label-free inference output from a small generated fixture.
- `test_temporal.py`, `test_artifacts.py`, `test-results.txt`: negative controls; synthetic examples are not performance measurements.
