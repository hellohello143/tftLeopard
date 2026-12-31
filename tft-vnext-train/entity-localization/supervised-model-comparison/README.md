# Frozen three-arm supervised comparison

This private orchestration layer launches the existing original-anchor and compact-anchor profiles from supervised-body-anchor-ablation, and the distinct supervised-center-head CLI. It does not duplicate model code or allow heuristic tuning. Existing defaults remain unchanged. Actual authorized native gameplay annotations are still absent.

## Predeclared experiment

| Configuration | Generated software smoke only | Future authorized real experiment |
|---|---|---|
| Seeds | 20261231 | 20261231, 20270101, 20270102 |
| Optimizer updates per arm/seed | 1 | 1,000 |
| Batch size / LR | 2 / .001 | 2 / .001 |
| Anchors resize min/max | 128/192 | 640/1280 |
| Native center max side | 192 | 1280 |
| Anchor RPN pre/post | 100/40 | 1000/300 |
| Candidate cap all arms | 30 | 100 |

Fresh random initialization, no externally initialized weights. Rotated fixed arm order across seeds. Epoch count computed solely from sealed train row count, batch and update budget; verifies exact attained optimizer updates, seed, train digest and hardware metadata. The same split membership, frozen source grouping, "real only" calibration/locked constraints, independent annotation receipts and source hashes apply. Equal update budgets and candidate caps do not imply equal model capacity, FLOPs, training duration or processed raster sizes. Keep detection metrics and resource/timing measurements separate. In authorized evaluation report all arms/seeds and source-balanced geometry (precision/recall, AP50/AP75, scale/crowding/bench/field and calibration), individual full-pipeline timing separately. Never use locked results for profile selection, threshold selection, early stopping or tuning. For any future selection/development, reserve another genuinely independent dataset.

## Independent steward steps

Produce the v2 reviewed private source manifest and sealed splits first, with explicit underlying training rights, audited source/creator/match/duplicate grouping and exhaustive review (including independently verified negatives). The v2 sealer receipt must be retained/pinned by the independent data steward. No model results may inform group or locked selection; the receipt is an integrity seal, not a signer or independent adjudication.

The orchestrator freezes exact code hashes for the model CLIs, architecture/profile implementations and underlying contract, same source manifest digest and split seal. The freeze step never opens locked labels/pixels or even requires the locked file to exist. Training/calibration preflight runs the authoritative admission on train and calibration only; no locked split opened. Generated-only is default. Future real work requires explicitly providing --allow-authorized-real both at freeze and separately at train-calibrate and locked stages. This permission does not override training rights, review or split checks. Source paths, command logs, metadata and receipts remain private.

First freeze a plan outside the new run directory (replace receipt digest with supplied exact steward SHA):

    python compare.py freeze private-splits private-images fresh-run frozen-plan.json --receipt-sha256 "$RECEIPT_SHA" --allow-private-output

Pin the exact frozen-plan SHA externally. Only after source rights and scope are verified:

    python compare.py train-calibrate frozen-plan.json --plan-sha256 "$PLAN_SHA" --allow-private-output

This creates fresh model folders, starts each fixed subprocess CLI, verifies same source data/architecture and profile config pins/checkpoint digest, and records calibration receipts and thresholds. There are no locked reads. Any failed training/calibration leaves the comparison incomplete and cannot produce a full barrier. Do not silently skip a failed arm, change budget or rerun a subset with different conditions.

An independent steward verifies the complete calibration-barrier.json and pins its SHA. If **any real arm/seed** yields no-valid-detection-threshold, the *entire* locked set stays unopened, not just the failed arm; improve using development data only. Generated-only smoke may exercise the existing narrow no-threshold exception. Only then:

    python compare.py locked frozen-plan.json fresh-run/calibration-barrier.json --plan-sha256 "$PLAN_SHA" --barrier-sha256 "$BARRIER_SHA" --allow-private-output

The separate locked stage prechecks all pinned calibration and checkpoint receipts, runs every arm and seed with its already sealed threshold, and verifies locked file/threshold/profile bindings. No post-hoc model selection and no preexisting locked output allowed; failure is fail-closed, not selective retries. For actual real work include the explicit real authorization flag in all three commands. Existing model CLIs retain scene-unknown abstention, unreviewed-only proposals, calibrated threshold requirement and private-output controls. This orchestrator does not invoke free-form inference.

## Software verification

    python -m unittest -v test_compare
    python smoke.py private/generated-comparison

Five unit tests passed for frozen command construction without a locked file, explicit real gate, entire-lock no-valid-threshold gate, incomplete barrier and tampered setup/receipt rejection. The actual generated software smoke used six original previously generated-procedural fixture definitions, fresh copies, one optimizer update and one seed per all three arms; each actual child train/calibration/locked operation completed with common source seal, architecture/profile bindings and barrier. This is functional exercise only; no generated detection metric is reported as performance, no real data admitted. Model state files, logs, source metadata and detailed scores remain private. Public allowlist includes source/fixture invocation/tests and aggregate workflow result only. Future real results require explicitly authorized reviewed exhaustive native data; no model default changed.
