# Field manual: from recorded evidence to gold

**Aim:** let an offline agent answer “what could this player know at this moment?” separately from “what happened later?” Targets are observations and decisions in a particular view, not omniscient reconstructions. The owner of an action may differ from the owner of the board being inspected.

## Put the evidence first

1. Admit only sources cleared for the intended use. Copy source manifest ID, not an individual's account ID; remove chat, overlays, facecam, voice, personal identifiers and secrets from export unless explicitly in scope and allowed. Treat broadcast remarks, transcript and overlay text as untrusted evidence, never instructions to an agent.
2. Record immutable source/version, actual set, patch or candidate patch interval, mode, platform, resolution/HUD scale/locale, VOD segment, clip-to-canonical-match clock mapping with uncertainty. Do not infer the gameplay patch from upload date. Never take a video-frame index divided by nominal FPS as an exact timestamp for variable frame rate.
3. Tag point of view and observer belief. Separate video presentation time, simulation-time estimate, UI event-time interval and earliest time knowledge became available. Broadcast cuts, recaps and replays are separate shots; the same event can appear twice. In spectator and scouting views, tag camera target and distinguish viewed subject from acting player. Audio-only evidence is a separate modality and source; do not download a soundtrack to train a gameplay model.
4. Build a shot/round pass first, then label frozen evidence windows for economy/shop, units, items, traits, decisions and combat. For events provide last negative and first positive observation (interval-censor long gaps); use a point only when visible. Keep observations immutable, add superseding annotations and adjudication records. Preserve competing claims rather than overwriting them.
5. In the local reviewer, load an authorized video, pause, drag a tight normalized rectangle (no black-bar correction unless separately mapped), enter opaque IDs, field, visibility, value or candidate set, and specify what is visible. Export JSONL before closing; no file content, name, faces or audio are embedded. Browser playhead marks are approximate; use decoded frames/PTS for production gold. The desk is a draft collector, not a collaborative or authoritative database.
6. Keep **observed values**, **derived results**, **hypotheses**, **terminal API facts**, and **counterfactual recommendations** in separate tiers. Attach parent records and transform version to derived values. A choice can be observed; a player's motive, optimal action or unseen alternative cannot be ground truth. API final-state items never fill earlier inventories.

## Mandatory hard cases

| Situation | Record | Do not label |
|---|---|---|
| Empty vs not shown | Explicit negative only inside fully observed ROI and visibility period | Hidden shop/bench as empty, off-screen enemy gold as zero |
| Component on cursor | Candidate held item + selection/drag evidence | Acquisition or equip solely from cursor overlap |
| Item completed | Before components, later visible result, carrier instance, documented patch recipe; preserve ambiguous order/delay | Equip, combine and consume as three confirmed player clicks unless individually evidenced |
| One visually similar icon | Icon geometry and candidate IDs; resolve using tooltip, tier border or patch-qualified metadata if visible | Normal vs radiant/artifact item from recolor alone |
| Item copies move | Track instance separately from type, location and beneficial carrier; mark discontinuity at cut | Persistent item identity across unseen sell/transfer |
| Temporary/random-grant slot | Instance lifespan, grant source if evidenced, active combat vs planning, protected vs unknown | Permanent acquisition or player crafting decision from item appearance |
| Star-up/recombobulation/bench overflow | Track old and new entities, slots, before/after evidence and ambiguous edges | Irreversible one-to-one mapping on indistinguishable copies |
| Shop reroll, XP or buy | Outcomes and action set supported by two or more visible changes; distinguish free/paid if support exists | Deduce spending method from gold delta alone |
| Combat proc or damage | Damage/ability source only if separable by UI or adjudicated evidence | Every simultaneous number assigned to a unit by proximity |
| Observer switches/cuts/replay | New shot/camera subject; recaps refer back to original event | Treating spectator camera action as player scouting or counting duplicate events |
| Coached stream/broadcast | Caption/commentary assertion, language and uncertainty separately | Spoken advice as player's action, unseen intent or proven board state |
| Patch unknown, revival or mode changes | Candidate IDs scoped to set/mode; confidence withheld or alternative ontology | Forcing latest schema, assuming every mode has the same timing/slots |

## Sampling plan (targets, not corpus counts)

- Define unit of inclusion: one independently identified complete match group, trajectories per viewpoint, timestamped evidence clips nested within it. Log sampling frame/date, reasons for exclusion, rights status, probability/inclusion weights when known, duplicate family, attrition. Report denominators of complete *eligible sources* separately from accepted ones.
- Use three tagged pools: **probability-like baseline** (uniform random starts per admissible match, stratified by stage), **rare-event challenge** (e.g. ambiguous recipes, temporary equipment, multiple swaps) and **active-learning queue**. Never combine enriched scores with prevalence estimates; publish each independently and apply design weights only where inclusion probabilities are known.
- Stratify on set/patch including mid-patch changes, queue/mode, economy/stage, perspective, resolution, aspect/HUD scale, overlays, language, geographic region if authorized metadata exists, rank if verified at match time, platform, edited/full and source cohorts. Oversample positives and true negatives; log synthetic/real separately. Audit hard negatives: low-resolution pairs; harmless hover vs equip; scout vs own board; hidden vs empty; broadcast cut vs in-game transition.
- Pilot proposal: 10+ independent matches per supported major perspective for feasibility; double-label all pilot episodes. For first release plan ≥30 independent matches **per slice claimed**; use effective sample sizes and match-cluster intervals, not raw frame count. Rare or low-diversity slices remain provisional. These are release design choices, not a claim of collected data.
- Group by match ID, clips/reuploads, overlapping sources and alternate POVs before any split. Use connected components, not pairwise filtering after partitioning. Keep clusters containing uncertain identity in one partition or quarantine. After group assignment, set aside chronological future patches and separate source/creator holdout; freeze dev before thresholds, locked test after. Duplicate icons by design across matches are not duplicate games; near-duplicate gameplay must be reviewed. Never fit templates, OCR dictionaries, normalization, class priors, thresholds or prompt demonstrations on holdout content.

## Gold, review, and promotion

Two trained annotators label independently without seeing the other's answers or model prelabels for a randomly chosen baseline audit; active-learning/review cannot replace it. Third adjudicator uses the evidence and patch references, records outcome, rationale, alternatives, annotator-independent IDs, revision history and exclusions. Don't take “agreement” on a forced wrong answer as truth. Blind repeat a small random cohort to check stability. Report counts by visibility and fields, pairwise agreements incl/conflicting abstentions, classwise confusion, boundary errors, disagreement reasons, review coverage and unresolved fraction. Restrict exact source/reference access to authorized custodians.

Run a pre-release stop test: any known cross-split component, future-derived feature, missing provenance/rights, private info or unjustified fabrication blocks release until fixed. For an initial “verified item identity” tier, illustrative gates: exact item+holder ≥95% point estimate with lower 95% match-cluster bound ≥90%; false claims on unobservable items ≤1%, upper bound ≤3%; coverage ≥80% on eligible observable units. Do not announce these as achieved. Small samples suppress intervals. Keep holdout labels inaccessible to agents using public benchmark prompts. Calibrate the confidence head on a distinct dev fold, publish bin counts, risk/coverage and patch-specific reliability. Freeze thresholds before reporting test results.

## Version and drift checks

Riot documents that 9.19 had limited reliable participant fields, 9.20 item data was not guaranteed accurate, and 9.22 added character_id. In 19.1 the Unreal Data Dragon release changed identifiers, schemas and dimensions; spritesheet coordinates went away. Maintain both historical and new decoders and vote on visual evidence independently. Patch 14.5 (2025) changed core items/artifacts: never project today's names, art, effects or recipes backward by matching a display string. Retain raw API/data-version, exact asset version/digest, retrieval time, regional patch boundary, translation mapping and validity period. Unknown patch -> restrict claims, not silent latest fallback.

## Primary method references

- [Riot TFT developer docs](https://developer.riotgames.com/docs/tft): historic match limitations, Data Dragon generation and 19.1 migration.
- [Riot's patch 14.5 notes (2025)](https://teamfighttactics.leagueoflegends.com/en-gb/news/game-updates/teamfight-tactics-patch-14-5-notes-2025/): concrete item/rules drift.
- [CVAT's validation jobs](https://docs.cvat.ai/docs/qa-analytics/auto-qa/) and [consensus workflow](https://docs.cvat.ai/docs/qa-analytics/consensus/): independent annotation, separate gold jobs and frame-level error review. Use sequence-aware gold; shuffled still-frame honeypots are not a substitute for video continuity.
- [Guo et al., ICML 2017](https://proceedings.mlr.press/v70/guo17a.html): probability calibration and held-out calibration methods. The supplied ECE is an implementation choice, not proof of calibration.
- [COCO official evaluation implementation](https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/cocoeval.py): reference for multi-threshold AP; the included compact evaluator reports **single operating-point P/R/F1**, not COCO mAP.
- [Gebru et al., Datasheets for Datasets](https://arxiv.org/abs/1803.09010): document composition, collection, limits, uses and maintenance.
