# Private source-balanced body review triage

A missing pre-label step between v2 intake and independent body-review receipts. It schedules reviews rather than generating labels, granting rights, changing splits, choosing known negatives or training a model. Existing trainer, editor and receipt validation remain authoritative. No current real source has been admitted by this tool.

## Local steward workflow

1. Prepare original authorized recordings/stills with the existing `../body-training-contract-v2/intake.py`, assign independent source/creator/match/duplicate groups and fixed partitions before considering the model, and obtain explicit authorization attestation. Keep source files and metadata private. The default is creator-disjoint; within-creator match-disjoint remains a more limited alternative.
2. Optionally produce a source-bound metadata-only hint sidecar. These hints are unverified triage observations, not annotations. Use unknown when a characteristic is not observable. Choose candidate controls (possible empty scenes) for human review, never assume them empty. For calibration and locked test, hints must be observed independently before predictions, and the planner refuses any machine disagreement field. Do not choose or edit the held-out source population based on model results. Training hints may include coarse model disagreement, with no predicted rectangles.
3. Run:

   ```sh
   python triage.py intake.json private-source-root hints.json private-review-plan.json \
     --train 240 --calibration 60 --locked-test 60 --allow-private-output
   python -m unittest -v test_triage
   ```

   An empty sidecar is `{"version":"tft-body-triage-hints/1.0","rows":[]}`. See `hint-example.json` for two fictional example rows with the allowed metadata vocabulary. Match exact source ID and SHA-256 to intake. Scene values gameplay/carousel/postgame/other/unknown; crowding sparse/moderate/crowded/unknown; scale small/medium/large/unknown; zone field/bench/mixed/unknown; empty control candidate/not_candidate/unknown; train-only model disagreement high/low/unknown. Only source-local observation, no identity or ownership.
4. **Steward only:** retain the private summary and hints. Send independent reviewers just their individual queue request (source ID, source digest, instruction), exact source and original intake; never show the full plan, hints, model disagreement, model predictions or other reviewers' work. Use the existing label editor and independent review receipt workflow. Require actual full-frame body annotation, explicit verified-empty assertion where warranted, and ignore/partial handling where necessary. Do not treat hints or pending requests as supervised examples.
5. Once reviews and rights are complete, run the authoritative contract and sealed prepare step. The triage result has no bodies, ground truth or admitted rows. A selected request is only eligible for review.

## Coverage and integrity

Within each explicit partition budget, reserve approximately one fifth (at least one if possible, leaving one other slot) for possible empty-control candidates and one separate gameplay request where available. Then prioritize least-repeated match, creator, recording and duplicate family; penalize perceptually near-duplicate candidates; favor previously uncovered non-unknown hint values; use train-only model disagreement as a later tie-breaker and exact source SHA as a deterministic final tie-breaker. Report shortfalls, group counts, selected and available hint distributions, including unknown. Group balance takes precedence over maximizing uncertain machine difficulty. Queue requests contain no metadata labels and no predictions.

No unauthorized, generated-source, diagnostic-only or already reviewed/in-progress row is returned as an eligible real-body request. No image bytes are read for rights-unapproved or explicitly diagnostic rows. Across all declared rows check exact IDs, SHA and declared group separation. For approved real sources, verify native pixels/hash/dimensions and screen cross-partition near-duplicates with the same conservative dHash threshold as the body contract, including already reviewed approved sources. Same-partition near duplicates are deprioritized, not silently relabeled or reassigned. Declared group and permission evidence are not independently authenticated by this script. Perceptual dHash is imperfect; final training admission must revalidate and manually resolve group/rights/near-duplicate risk. Reviewer receipts must remain pinned to the exact original manifest.

The tests use only original generated noise fixtures with mock rights fields for branch coverage; no actual media, capture metadata, source requests or private rows are exported. This is scheduling infrastructure, not a detector or actual measured model improvement.

## Why the next effort should be data

The previously retained negative body diagnostic included 50 selected field and 8 selected bench references, of which 35 were clear and 23 partial. The unchanged ridge cap16 matched only 13/58 total and 1/8 bench. These were partial, nonqualification diagnostics, not supervised annotations. Crowding, scale, empty-control, neutral and arena-specific exhaustive coverage remain unmeasured in that set; do not infer coverage from the proposal counts. A first meaningful new intake needs rights-reviewed, source-diverse native frames across many independent games: clear and partial-visible field bodies, markerless bench, different arena skins/stages/scales, crowded and sparse scenes, actual observed neutral bodies, and independently reviewed full-frame non-board/empty controls. The prior target of 300–500 native frames from 20–30+ games remains a proposed starting point, not a guarantee.
