# Private cost-aware body review triage v2

Additive scheduler for future approved source intake. v1 remains unchanged. This version treats a caller's estimated human person-minutes as the resource, rather than assuming every frame costs the same, and reserves distinct review strata. It creates requests only: no labels, rights grants, split changes or known-empty assertions. Generated allocation tests are not evidence of time saved.

## Inputs

Use unchanged v2 training intake and its reviewed-rights attestations. This planner calls the prior triage validation unchanged: declared source/creator/match/video/duplicate grouping, exact source SHA and native dimensions, conservative cross-partition dHash screening on approved sources, no opening rights-unapproved or diagnostic-only media, no already reviewed rows for scheduling.

Sidecar version tft-body-budget-triage-hints/2.0; each row is an exact source ID+SHA bound prelabel observation, with mandatory caller estimated_minutes (whole person-minutes 1..120). The estimate must reflect **total expected reviewer and adjudicator effort for that request**, including independent second review where required, not a model's guess. Missing estimates leave eligible frames unscheduled; invalid values stop. No labels or machine boxes accepted. Same scene/crowding/scale/zone/possible-empty hints as v1 with unknown supported. Training-only optional model_disagreement high/low/unknown, zero_prediction yes/no/unknown and miss_suspicion high/low/unknown; any such key on calibration, locked or diagnostic is refused even if unknown. Zero predictions are a potential failure signal, never evidence of an empty or negative source. Source diversity and independent human observation, not actual model errors, drive held-out selection.

Example schema with fictional values is in hint-example.json. Pin the seed before selection, do not rerun or change the held-out candidate pool based on model outputs. A queue request does not satisfy either negative review or training admission.

    python budget_triage.py intake.json private-source-root hints.json private-plan.json --train-minutes 600 --calibration-minutes 120 --locked-test-minutes 120 --seed 20261231 --include-comparison --allow-private-output
    python -m unittest -v test_budget
    python bench.py

Steward only gets the private estimated-cost and stratum summary. Give each independent reviewer just their source ID, content digest, source and exact intake, not the entire plan, machine hints, priorities, cost estimate, predictions or other reviews. Complete actual labels using the existing independent body receipts and editor. Final supervisor revalidation remains required.

## Allocation

Per separate partition budget, reserve 20% for seeded group-balanced random requests, 20% for possible empty/non-board candidate controls and 20% for training hard/suspected missed cases (training only); held-out has zero hard reserve. The remaining budget and any unused reserve flow to group-balanced coverage. Each pick fits the remaining person-minute allowance. Prefer least-repeated match, creator, video and duplicate-family groups, then penalize same-partition perceptually near duplicates; coverage selection favors new observed strata excluding unknown, hard prioritization uses suspected miss/zero predictions/disagreement, ties use deterministic seed+source digest. The random control uses the same grouping, near-duplicate penalty, seed and person-minute constraint but no strata quotas. Reservations can fail to fit expensive cases or incomplete observation-source input; summaries report spent and unspent reserve minutes, counts and observed strata, never fictional negatives. These are simple greedy reservations, not a proven optimal human-effort scheduler.

## Equal-budget generated allocation example

48 original generated non-game noise fixtures, mock attestation branch fields, deliberately fictional observations and costs. No real source rights or labels. Same candidate sets, seed and minute budgets for both strategies.

| Partition / budget | Stratified spent / requests / match groups | Group-random spent / requests / groups | Possible empty candidates stratified / random | Hard train hints stratified / random |
|---|---|---|---|---|
| Train / 80 | 79 / 13 / 6 | 78 / 12 / 6 | 6 / 6 | 5 / 4 |
| Calibration / 50 | 49 / 7 / 3 | 48 / 6 / 3 | 1 / 0 | n/a |
| Locked / 50 | 50 / 9 / 3 | 50 / 9 / 3 | 3 / 3 | n/a |

The example confirms budget arithmetic and strata inclusion without losing group coverage; it does **not** measure human annotation time or improvement. More/harder examples only help where actual reviewed sources warrant them. Nine generated fixture tests cover deterministic budget/sampling, unknowns not negatives, zero budget, missing or invalid cost, forbidden heldout machine hints, no rights-unauthorized source read, exact binding and split leakage. Public allowlist contains only original code/test generators and aggregate fictional allocation outcomes.
