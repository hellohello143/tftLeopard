# TFT Leopard iteration ledger

Purpose: retain a reproducible account of experiments, prevent benchmark cherry-picking, and use actual failures to select the next improvement. Every number must identify its dataset type and unit of evaluation. A better synthetic metric is not evidence of better current-patch gameplay recognition.

## Initial real-image experiment release

Commit: `4b5fd78ae1453c25f896ca28d351f7a4a1bbd95e` (2026-12-30). Public release contains original code, license notices and aggregate results. Real-image checkpoints and source-level materials remain private. See repository README for links.

| Experiment | Corpus | Holdout | Baseline | Candidate | Decision |
|---|---|---|---|---|---|
| OCR transfer | RF100 historical client stills, 35/7/7 date group split | 21 readable fields, no hidden fields | 17 correct, 0 wrong, 4 abstain | 20 correct, 0 wrong, 1 abstain | Experimental candidate; matched prior score, no production risk guarantee |
| Unit localization transfer | Same historical source stills | 48 original reference boxes, IoU≥.50 | TP22 FP39 FN26, F1 .404 | TP40 FP44 FN8, F1 .606 | Experimental class-agnostic candidate; incomplete labels |
| OCR external model audit | Older historical diagnostic, seen development | 32 visible + 4 hidden opportunities | Stock Tesseract 11 correct / 0 wrong | tessdata_best 0 correct / 0 wrong | Reject as replacement under this protocol |
| Prior temporal filter | Procedural causal sequences | Severe corruptions | Prior strict gate | 94.20% accepted precision at 23.39% coverage | Fails severe family gate, improve training and abstention |
| Prior HUD layout | Historical client stills | 32 readable fields | Synthetic layout | 1/32 readable proposal | Failed historical transfer; train on real ROIs |

## Improvement loop

1. Freeze the current benchmark inputs, evaluation rules, baseline and model digests before choosing a candidate. Source-family or game split precedes any hyperparameter search.
2. Prioritize actual error modes in descending downstream impact. Six independent lanes: labeled source acquisition; OCR/glyph robustness; localization and identity; temporal tracking; OCR/ROI adaptation research; systems verification/packing.
3. Log training evidence: unique real examples versus procedural samples, held-out groups, checkpoints, test thresholds, timing and failure cases. Never count augmentations as independent games.
4. Evaluate on prior diagnostic sets (regression only) and genuinely new held-out families separately; record both favorable and unfavorable results. Confidence and abstention must be considered together. Report coverage and false accepts for unknown/hidden state.
5. Promote only experimental candidates when they improve a predeclared metric without unacceptable regressions. Production promotion requires representative match-, creator- and patch-separated video evidence, calibrated risk, end-to-end test coverage and authorization for data and weight use.
6. Package public-safe first-party source and aggregate reports under version control; private source records and real-derived model artifacts stay in a separate authorized location. Verify release head and checksums, then refresh this ledger. A new run picks up unexplored work, not duplicate jobs.

## Current priority queue

- OCR: robust synthetic glyph sizes/resolution and corruptions, rare repeated digits, hidden negatives and true rejection; retain private historical transfer as candidate.
- Localization: train and evaluate identity only for supported classes, measure unsupported-class rejection; improve body geometry and independently verify incomplete reference labels.
- HUD: learned anchor/visibility candidates, stage location shifts, arbitrary aspect ratios, overlays and native resolution transforms. Compare against fixed ROIs; old geometry is not current PC coverage.
- Temporal: train against burst misses, overlay/cut/scout, scene boundaries, PTS gaps; evaluate old cohorts and unseen corruption families with causal no-imputation semantics.
- Acquisition: obtain accessible genuinely labeled modern stills and authorized native VODs; preserve provenance; distinguish thumbnails from original resolutions.
- Integration: unified offline candidate interface, benchmark replay, no promotion; audit code tests and throughput before publishing.

## Second real-image iteration (same historical research split)

- HUD localizer: 21/21 IoU≥.50 exact boxes vs fixed 19/21 and old synthetic 0/21; same private reader subsequently read 20/21 correctly, zero incorrect accepts. Seen diagnostic replay: 32/32 exact crops, 4/4 hidden withheld; 29/32 correct OCR, 1 incorrect, 2 abstentions. Not a whole-system independent test. Explicit viewport resize consistency and unsupported geometry tests pass.
- Identity: 10 supported classes (144 original gallery crops, 720 transformed training rows); known oracle-box crop top-1 14/19, top-3 17/19. Calibration set only two supported labels: operational gate abstained all 48 heldout crops, including 29 OOV. No deployable identification claim.
- Independent QA: same heldout OCR replay reproduced 21/21 prior and tuned value/score outcomes; 11 generated contract tests passed. Warm generated 640×640 CPU medians: entity model 277.8ms, three PP-OCR tiny crops 98.3ms, three PP-OCR medium crops 1,635.5ms, three private adapted OCR crops 1.88ms. Timings exclude decoding, full VOD work, modern layout detection, review and storage; they are not production FPS.

## Third iteration: runtime, robustness, and benchmark trigger

- Warm historical full-frame HUD (scene + localizer + three OCR candidates), 56 runs across seven historical engineering stills: median 26.1 ms, p95 46.9 ms, max 56.7 ms; decoder timing separately. This is not full entity/frame processing and not a modern held-out result. Scene routing 7/7 historical test, 11/12 old diagnostic (one abstain); all three native CN diagnostic samples deliberately withheld because geometry is unsupported. Stage occlusion stress exposed remaining top-HUD vulnerability.
- Temporal gap-aware v2: two models trained from 432,808 original generated candidate rows each (620 episodes). New untouched hard corruption family: prior strict 88.78% precision / 9.92% coverage, gap-aware strict 92.14% / 9.41%, high 96.42% / 4.44%; no outputs among 47,640 masked opportunities or during 7,307 visible OCR misses. High precision with low coverage is not solved temporal recovery. Original synthetic demo and numeric JSON checkpoint shipped; 23 artifact/structural tests passed.
- Requested benchmark trigger: after genuinely held-out core HUD correct/readable ≥95% (abstentions are misses) AND warmed full-frame HUD ≤100 ms CPU, freeze the system and assign two acquisition workers to source 1,000 truly distinct labeled screenshots. Lock benchmark by source/game/creator; include hidden/occluded opportunities, modern geometry; no tuning on that final benchmark. Preliminary small historical accuracy and speed are numerically encouraging, not a representative native-data qualification.

## Iteration 4: current-set shift and measured gates

- Stage visibility gate: 56/56 generated fully obscured stage opportunities withheld and 35/35 cropped/unsupported stress opportunities withheld; new two exact historical images (same-era dates, not independent modern matches) yielded 5/6 correct OCR, 0 wrong, 1 abstain. Combined historical diagnostic 25/27 = 92.6% actual correctness; p95 warmed stage+scene+localizer+OCR 59.882ms on repeated seven historical frames. Independent QA replay reproduced 25/27 and measured p95 79.46ms on those seven. Three native CN examples deliberately withheld, not a successful native full-frame run. Benchmark gate not met.
- Expanded identity: 260 composite reference images plus two exact new historical client stills. 59-class composite learner correctly forced 122/122 composite reference labels (likely reused source sprites); on real two-image oracle crops only 10 correct/1 wrong/6 withheld. Safer withheld-8 stress arm 5 correct/0 wrong/12 withheld, including all five out-of-vocabulary targets. Old source sprites are not evidence of competence on Set 19.
- Synthetic OCR robustness and candidate-selection models improve selected stress precision, but visible correctness/coverage tradeoffs and mixed real regressions fail the 95% gate. Keep existing historical OCR candidate and evaluate a new dedicated level classifier.
- Item-slot model: 360 original procedural scenes, 6,424 slot examples. Shifted synthetic heldout state accuracy 91.9% (baseline 41.5%); 28 unknown-to-empty errors and 24 unknown-to-occupied mean no promotion. Guard reduces false asserts with coverage tradeoff. Real diagnostic only, no verified item identity.
- Temporal chain-v3: 172,440 generated candidate rows. Novel hard corruption holdout precision/coverage prior 77.49%/8.20%, chain 89.98%/8.39%, high 95.30%/4.10%. Both independently calibrated event verifier gates abstain; extreme event evidence bottleneck (6 of 1,249 human-observable transitions sensor-supported). Focus adaptive causal sampling.
- Current priority shift: actual 2026 Set 19 global PC gameplay screenshots and current official unit identifier/visual references. Five genuine 19.2 gameplay previews verified from December 17/29 VODs (480x360 static letterboxed; not native or independently cleared training footage). Old RF100 kept as development/regression, not primary identity training for 2026. Official current roster JSON 16.24.1 confirmed 94 champions.
- Use `python tft-progress/evaluate_gate.py tft-progress/PRELIMINARY-GATE.json` to check aggregate readiness; eight tests ensure abstentions count as misses, timing is genuinely full-frame, and hidden opportunity accounting cannot be bypassed. Evidence assertions must come from independent verification, not caller optimism.

## Current Set 19-focused research (2026-12-30 14:20 Toronto checkpoint)

- Current-set factual references: 94 official 19.2 champion IDs and 188 verified portrait/icon assets retained privately. Three named shop diagnostic source groups (one patch-unknown, one official staged, one Dec guide) rank 26/26 correct, 21 accepted, 0 wrong, 5 withheld; no board-body accuracy claim.
- Current 3D body references: 105/105 exact 19.2 client model files verified (94 canonical bases + 11 named forms), 520 actual rendered reference views, 93/94 usable gallery base IDs after quality filtering; Graves framing repaired in a subsequent visual smoke. Compact rendered-only pose test: 453/600 top1, 187 correct admitted, 6 wrong, 407 withheld. On seven independently corroborated staged body crops (six source groups), top1/top3 1/7, all withheld. Separate current Dec K'Sante contextual diagnostic also withheld without correct rank. Actual board identity transfer failed; dense view/embedding experiment must improve independently.
- December static visual acquisition: 93 previews across 31 initial video groups, 30 relevant frames upgraded to 1280×720 (same underlying frames, zero new independent counts); 81 fresh static previews across 27 additional video groups, two own-shop full HUDs and one partial. 20 official Set19 pre-release 720p demos, 33 alternate same-source frames; 46 coarse body boxes independently corroborated, 7 staged specifically named body crops. Actual capture patch often unverified, PBE possible on one source; no locked 1000 acquisition.
- Modern HUD QA: 720p v1 heldout nine stage fields 2/9 correct, 7 abstain, 18 other hidden fields withheld, p95 158.81ms warm; three targeted own-shop diagnostic screenshots v1 1/7 and v2 2/7 exact, zero wrong, two hidden withheld, v2 p95 130.6ms genuine attempted region inference. Current gate fails. In contrast, reviewed crop PP full-token readback was 18/18 on one official pre-release publisher group including 1036 gold. Reviewed crop modern live-context/targeted diagnostic 15/16 correct; this is not automatic accuracy or independent representative match evidence. Focus on modern source-aware layout and own-POV visibility.
- Item rejector v2 generated shifted testing improves selective precision 40.58%→95.44%, unknown→occupied 31.02%→.16%, unknown→empty 8.56%→1.62%; visible correct+IoU coverage drops from 76.14% to 20.14%. Conservative shortlist only, no automatic production promotion.
- Fixed 5fps remains baseline: two reserve/adaptive policies did not match dense utility despite modeled cost reductions. Separate ROI budgeting experiment underway.
