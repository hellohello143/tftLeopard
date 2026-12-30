# Research roadmap

A good dataset is built by measuring where the extractor fails, not by labeling more uncertain guesses. The experiments below are goals, not shipped capabilities or promised dates.

## Next gate: independent native footage

Build a permission-cleared evaluation set with verified source provenance, creator/game-family groups, native resolution, patch and layout strata, plus actual hidden or unreadable fields. Freeze a holdout and evaluation protocol before model/threshold selection. The current operational study target is ≥95% correct readable HUD fields (abstention counts as a miss), ≤100 ms warmed full-frame CPU HUD inference, then a locked 1,000-screenshot evaluation. The preliminary historical engineering replay does not meet the independence condition.

- Automatic viewport and geometry localization, including modern UI, choices and panel transitions.
- Recognition and calibrated abstention across resolution, compression, language and patch changes.
- Class-agnostic localization before open-set identities; real out-of-vocabulary and conflicting-label evaluation.
- Distinguish battle and planning views, POV switches, item and entity transitions, and event availability over time.

## Dataset and review

Expand the versioned schema for items, traits, units, boards, combat events and economy where real evidence permits. Collect original timestamps, reviewed bounding regions, source and model hashes, visibility/unknown status, and annotation disagreements. Keep raw media rights-scoped and store downstream candidates separately from confirmed facts.

Review workstream: [data program](../tft-vision-next/data-program/README.md), [schema](../tft-intelligence/workstreams/schema/README.md), [quality](../tft-intelligence/workstreams/quality/README.md).

## Production engineering

Scale only once the evidence and calibration gates are met. Benchmark end-to-end authorized video decode, sampling, localization and candidate inference; use persistent model sessions, selective review and bounded queues. Track precision-risk against coverage and cost, not FPS alone. Preserve provenance through idempotent shards, failure/retry, and revocation handling.

Review workstream: [systems plan](../tft-vision-next/systems/README.md), [integration QA](../tft-public-footage/integration-qa/code/README.md), [temporal review](../tft-vnext-train/temporal-filter/integration/README.md).

Current work and decisions are tracked in the [experiment ledger](../tft-progress/EXPERIMENT_LEDGER.md).
