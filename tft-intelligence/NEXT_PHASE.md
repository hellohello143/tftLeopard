# Production continuation — build the true massive TFT dataset

Priority: finish the evidence pipeline, then scale only what demonstrates high precision. Quantity of public URLs is not a dataset-quality metric.

## Phase 1 / First real capture cohort

Acquire 30–50 complete, consented current-set games from varied ranks, regions, aspect ratios, UI languages, streamer overlay/no-overlay and desktop/mobile where available. Obtain explicit permission for analysis, model training and derivative labels as distinct grant scopes. Use normal original recordings or platform-permitted exports. Register exact bytes, retention, source family, canonical match, patch and POV. Segment full matches with verified PTS/game time anchors; preserve invalid/replay regions. Record genuine source rights and never label uncertain footage as a specific player or patch. Consent and Riot application approval before broad publication.

Select a chronological, grouped 10–15 game gold holdout, independently annotate two raters and adjudicate disagreements. Split creator families, duplicates, re-encodes and POVs before sampling any frames. Use rare items/round transitions/obscured HUD and offset scene cuts as stress cases. Annotate a small timed sample densely before expanding.

## Phase 2 / Perception capabilities

Train/evaluate separately: scene & HUD view type, localized OCR digits/name tags, shop slots, champ ID/star/health/mana, board/bench hex assignment, item identity/slot/stack, traits and tiers, augment/item/encounter choices, loot, combat effects and outcomes. Use exact patch static references, not old sprites for modern Unreal. Keep unknown/not-visible abstentions. Compare OCR engine, icon retrieval and detection models with real held-out labeled crops; report per-field, per-region and per-patch metrics. Use adaptive sampling: sparse stable planning frames, high-density bounded windows around shop roll/buy/upgrade/equip/sell/board change and combat transitions; avoid processing all duplicate stable frames. Model temporal identity tracking and event inference separately from detections. Preserve candidate scores and calibration.

## Phase 3 / Production data

Design content-addressed object storage plus versioned manifest, immutable raw annotation/observation layers, reviewed state/event layer, terminal outcomes layer, derived targets and feature-contract layer. Write typed Parquet by patch/queue/partition/corpus; save global dedup and equivalence manifest, source rights/tombstones and transform versions. A game belongs to exactly one split across all frames and derivatives. Use stable local identities, no names/PUUIDs in published outputs. Include source-time and game-time mappings, normalized evidence boxes, view masks, known/unknown status, confidence and inter-rater disagreement. Track lineage and corrections across release IDs.

Publish dataset card plus coverage dashboard with denominator and missingness by patch, device, region, rank, POV and game phase. Add agent tools for field search, match search, round snapshot, action history, items over time, board occupancy, evidence and cohort statistics. Define outputs per access scope; no arbitrary SQL/raw evidence exposure in a temporally restricted task. Avoid current-game coaching or hidden-state reconstruction. Validate all claims and run regression suites per patch; versioned evaluation reports must be generated from real gold, not synthetic fixtures.

## Phase 4 / Scale milestones, conditional on quality and rights

30–50 games (gold and viability), 250 games (pipeline stress), 1,000 games (versioned collection), 10,000+ (only once rights, cost, storage, quality and compute are proven). Track actual unique completed games, footage hours analyzed, source-backed obs, distinct fields, per-field known rate, item lineage completeness, human agreement and precision/recall, evidence availability, real independent gold groups, processing minutes/GPU-hours/$ per VOD, and rights conflicts. Do not describe target counts as achieved. Train an offline model to reconstruct player-visible game state, then evaluate retrospective action analysis with time-safe features.

## Codex continuation instruction

Use this repository as the executable baseline. Read README, AGENT_GUIDE and each workstream README. Run verification first and inspect actual reference counts. Do not rewrite the project into a demo or invent a training corpus. Keep schema/data/source compatibility, clearly mark synthetic fixtures and source limitations, and add real footage by a scoped grant manifest. Work in independently testable commits; add tests and deliver a reproducible training/evaluation report for the first real cohort. Before any public-facing release check Riot developer registration requirements and the rights of each source, including source clips. Public metadata does not confer media training or redistribution permissions.
