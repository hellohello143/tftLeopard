# Temporal gap / corruption v2 — independent synthetic candidate model

This is **generated structured sensor training, not real TFT footage or pixel recognition**. Previous checkpoints remain unchanged in `../temporal-filter/`. The objective is better candidate integrity under realistic-looking missing OCR bursts, overlay distortion, cut/POV resets and irregular presentation times. The old toy vision model's strongest rich causal classifier was 97.96% precision/40.65% coverage on normal, 95.82%/32.87% on mixed-shift, 94.20%/23.39% on novel severe generated sensors. Severe failed its 95% point precision target. The new experiment predeclares architecture, split sizes, gates and metrics in `plan.json` before training.

## Design

- `gap_simulate.py` constructs original structured sensor packets from disjoint generator episode indices/seed ranges. Burst OCR failure differs from physically occluded regions: a human-visible field can have no current detector candidate, while a genuinely masked field becomes ineligible. Overlay bursts suppress some regions and corrupt the remaining candidate readings, often with persistent false values. Camera edits and scout/replay/unknown views, unsupported patch scope, and presentation gaps are hard discontinuities. New severe family combines additional corruptions with an independently seeded strong base sensor corruption regime. The scenario label is not emitted as an inference feature.
- `gap_model.py` adds gap-aware current-candidate ranking to the prior rich feature stream. During a **visible OCR miss**, at most 1.2 seconds of decaying internal previous evidence may be kept solely to rank a later *present* candidate. The missing sample yields no features and no value. Any hard mask, cut, phase/POV/subject/patch/source change or long gap resets state. Current candidate set is mandatory; previous value is never inserted. Input evidence remains content-addressed. Gap recovery metadata is explicit and always says no value carried. Existing conservative EventProposer is retained, with no event continuity through missing or hidden intervals.
- To isolate new features from broader generator training, both models fit the exact same training episodes and fixed gradient-boosted tree configuration: one existing rich causal feature set, one gap-aware feature set. The previous frozen rich strict/balanced models are retained as comparisons. Portable JSON tree scoring matches sklearn and per-row Python scoring to <1e-9 on 2,000 deterministic sampled training rows.
- Calibration gates are fixed before evaluation: strict 95% or high 97.5% accepted precision on **each field and each of four separate synthetic calibration domains**, at least 100 accepted per field/domain; failed fields abstain entirely. Prior test sets are replays/regressions (not newly independent evidence). Only new hard/moderate held-out families are fresh. Model weights and thresholds are frozen first.
- Every model must reject ineligible masks and current OCR absence; no causal claim or action-confirmed value is promoted. Event intervals remain proposed changes only.

## Run

From this directory:

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1
python -B -m unittest -v test_gap
python -B train_gap.py --previous ../temporal-filter/rich-results/model.json --out reproduce
python -B infer_gap.py --model results/model.json --input demo-sensor.jsonl --out candidate-replay.jsonl
```

The model artifact is private local data (JSON tree nodes, no pickle). Benchmark batching computes only per-record model scores over features built in chronological order; future frames do not enter state features. The label-free replay verifies the exact generated episode source digest and rejects gold-bearing input files. No new runtime dependency beyond previous training numpy/sklearn. Inference default uses portable tree scorer and standard library.

## Scope and limitations

The synthetic generator supplies exact visibility/view/patch metadata; actual scene classifiers and real sensor errors are untested. Synthetic score corruption is intentionally broad, not a measured probability model of actual TFT video. Missing detector candidates remain missing, so coverage denominators include eligible human-visible fields even when OCR fails. Any retained evidence after a visible OCR miss is not proof of unchanged state, and cannot create a value. Unknown patch scope and physical occlusions block immediately. No real game stream, game label, source media, or copyrighted asset enters this experiment. A real rights-cleared current-patch video and independent gold remain prerequisites for real accuracy claims and production promotion.

## Frozen measurements

Training finished in 249 seconds end-to-end including regeneration, two fits, four separate calibrations and five test evaluations (CPU threads restricted to one). Each tree classifier fit **432,808 candidate rows** from 620 independently generated training episodes. Model and threshold choices were frozen before any evaluation; the old checkpoint reproduced its earlier counts exactly on all three prior test splits.

Precision here means fraction of accepted generated candidate readings equal to independently stored synthetic field values. Coverage counts all human-visible fields, including missing detector candidates. These are not real TFT accuracy scores.

| Policy | Prior normal replay | Prior mixed replay | Prior severe replay | New moderate dropout | New hard combined dropout |
|---|---:|---:|---:|---:|---:|
| Previous rich strict | 97.96% / 40.65% | 95.82% / 32.87% | 94.20% / 23.39% | 95.64% / 25.65% | 88.78% / 9.92% |
| Previous rich balanced | 95.95% / 64.72% | 90.68% / 54.10% | 85.92% / 40.49% | 90.33% / 45.18% | 69.58% / 22.86% |
| Expanded training, old rich strict | 98.14% / 37.81% | 96.44% / 30.88% | 94.95% / 22.70% | 96.18% / 23.91% | 90.73% / 9.61% |
| **Expanded gap-aware strict** | **98.17% / 37.75%** | **96.35% / 30.90%** | **95.13% / 22.99%** | **96.33% / 23.77%** | **92.14% / 9.41%** |
| Expanded gap-aware high (97.5% cal goal) | 99.06% / 19.97% | 98.06% / 16.84% | 97.88% / 12.85% | 98.05% / 11.89% | 96.42% / 4.44% |

Previous-severe replay improved 0.93 percentage points in accepted precision at near-same coverage, crossing the 95% **point** target (episode bootstrap CI 94.38–95.93%; not a confidence-bound certification). New hard corruption improves over the old strict model by 3.36 precision points and expanded-training-only by 1.41 points. However, the new hard strict policy **misses the 95% point goal and 20% coverage goal**; high policy gets 619/642 correct (96.42%, CI 94.86–97.77%) but misses its 97.5% goal, with only 4.44% coverage. It is a conservative review candidate, not a release-ready model.

### Specific recovery slice

The first two present-candidate samples after a visible OCR miss were analyzed independently from other samples.

| Policy | New moderate after-miss | New hard after-miss |
|---|---:|---:|
| Previous rich strict | 242/264 correct (91.67%, 19.88% coverage) | 15/21 (71.43%, 5.60%) |
| Expanded training only | 227/246 (92.28%, 18.52%) | 14/21 (66.67%, 5.60%) |
| Expanded gap-aware strict | **222/228 (97.37%, 17.17%)** | **17/23 (73.91%, 6.13%)** |
| Expanded gap-aware high | 85/88 (96.59%, 6.63%) | 2/4 (50.00%, 1.07%) |

The new gap features improve moderate post-outage precision substantially compared with equal-training ablation, with a modest coverage reduction. Hard recovery remains both unreliable and low-support. For all five policies across five cohorts, **0 accepted readings on 47,640 ineligible fields and 0 accepted on 7,307 visible-but-no-candidate OCR misses**. Given oracle input masks this is a verified software property, not real-world visibility detection accuracy. All outputs current candidate only.

In the new hard combined family, gap-aware strict overlay slice precision improved to 496/532 (93.23%) from previous 499/574 (86.93%); post-cut/view-reset precision improved to 420/468 (89.74%) from 428/503 (85.09%). Coverage remains low (~6–7%). High gate gets 250/257 (97.28%) under overlay and 163/171 (95.32%) after reset.

### Events

Do not conflate field precision with action precision. Existing conservative event consumer does not bridge missing candidate intervals. On new moderate only 5 of 7 strict interval proposals matched, among 1,424 generated observable changes; on new hard 1 of 1 matched, among 1,037 changes. The high policy emitted zero hard events. These samples are too sparse for an event accuracy claim. Zero action-confirmed flags across all cohorts; typed hypotheses remain separate. Event recall and reliable visibility/scene sensing remain primary blockers.

### Artifacts

- `results/model.json`: frozen private JSON checkpoints and gate metadata, including prior checkpoint digest and plan hash.
- `results/benchmark.json`: per-family counts, accepted precision/coverage, match-group bootstrap intervals, fields and adversarial slices, event metrics and exact dataset digests.
- `summary.json`: compact integration summary with blockers and exact selected counts.
- `demo-sensor.jsonl`, `demo-gold-separate.jsonl`, `demo-candidates.jsonl`: one generated *training* episode for inspection only. Its 96 frames show explicit missing OCR abstentions (63) and 92 current-candidate outputs. Not a holdout or performance claim.
- `test-results.txt` and `MANIFEST.sha256`: structural/contract checks and local artifact hashes.

**Recommendation:** retain gap-aware strict as the new experimental default for review, fall back to high gate for a lower-coverage investigation path and retain original checkpoints for regression. Do not promote generated outputs or turn any reported metric into a claim about real-game OCR. New harder simulation remains a diagnostic; actual rights-cleared contemporary recordings and blinded human gold are necessary.
