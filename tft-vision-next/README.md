# TFT Atlas — Vision vNext
**Architecture and research packet — 30 December 2026.** Six GPT-6.2 Astra specialist workstreams coordinated into one plan. This is a researched design, measured screenshot diagnostic and runnable engineering controls, not a trained gameplay model or a new annotated VOD corpus. Preserve the v0.1 evidence infrastructure; apply vNext in tested increments.

## Decision

Build **a specialized, evidence-grounded hybrid vision system**, not a general-purpose VLM narrating every frame. Locate UI at native resolution; run calibrated task-specific recognition; track objects and their changing relationships; then reconstruct observable state and events with explicit uncertainty. Reserve larger vision models and human reviewers for difficult or novel cases.

### What actual testing revealed

The cloud YouTube player opened two Set 19 uploads but could not play the media. Instead, 12 real historical RF100 screenshots were verified against source hashes for private local diagnostics (640×640 stretched images; no image redistributed here). The existing OCR gave just **2 correct of 32 visible fields**; 30 abstentions, zero wrong accepted. On six previously unused images, a fixed contrast/consensus strategy read **5/16** vs **2/16** stock OCR on that slice; neither accepted a wrong value. All 12 are now development data. The later digit-isolation experiment recovered **7/12 stages**, previously unrecognized. Combining that tuned stage pass with the other tuned level/gold pass yielded **18/32** development fields, zero wrong accepted, 14 abstentions.

These are manually localized and visibility-gated fields, not automatic layout accuracy, independent match-disjoint evaluation or a full VOD test. Source hashes, raw candidates, reproduction scripts and limitations are in cloud-diagnostic/ and ocr-specialist/. The tiny original stage glyphs measured about 8–9 pixels high. No architecture can recover missing source pixels as evidence.

## Architecture

1. **Ingest and decode**: verify completed, rights-cleared source, exact game context, source SHA, patch and PTS. FFmpeg native resolution and timestamps. Cheap scene/view/overlay routing; automatic landmarks + source-space transforms; adapt cadence on changes.
2. **HUD recognition**: repair geometry/aspect/visibility before comparing Tesseract, tight-glyph method and [PP-OCRv6 recognition](https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/module_usage/text_recognition.en.md) tiny vs medium on the same crops. Use a compact digit/CTC reader if generic OCR still fails on cleared labels. Gold/level/HP, stage/round and fractions need distinct grammars. Grammar validates; never supplies a missing value or separator.
3. **Entity localization**: compare [RT-DETRv2](https://arxiv.org/abs/2407.17140) R18vd with geometric panel/slot baselines and overlapping native-resolution tiles. Detect panels, cards, unit bodies, item and star glyphs, then map planning unit footpoints into per-view hex geometry. Unknown cells are allowed; do not force identity from a box.
4. **Identity**: compare patch- and surface-specific masked image templates with [DINOv2](https://github.com/facebookresearch/dinov2) S/14 embeddings; train a small gameplay appearance head only after labeled source rights. A shop portrait is not a 3D body. Separate 2D inventory/shop art, equipped item, body, tooltips and holders. Modern catalog has two Akali IDs and 32 augment-display-name collision groups. Key by engine/patch/mode/locale/surface/provider ID, not name. [Riot's Set 19 migration](https://developer.riotgames.com/docs/tft#tft-data-dragon-changes-beginning-with-set-191-on-december-1-2026) changes images and IDs. Distinct item instances remain separate.
5. **Temporal reasoning**: compare fixed-slot, two-pass [ByteTrack](https://arxiv.org/abs/2110.06864) associations, null-aware graphs, patch constraints and optional [ActionFormer](https://arxiv.org/abs/2202.07925) retrospective proposals. Track item class, instance, location and carrier separately. Store raw PTS, view, causally available evidence and alternatives; distinguish state differences from action causes. Never fill gaps with imagined purchases/equips or hidden/future fields.
6. **Review and publish:** independent human gold and selective local VLM proposals for unresolved cases; no VLM grading its own labels. Convert admitted candidates to immutable validated release and typed Parquet shards/JSONL with exact source pointers and lineage. Keep retrospective and causal cutoff/POV views separate.
7. **System:** persistent batched OCR/model workers; exact crop cache keyed by grant/model/patch/preprocessing; bounded change-triggered bursts and periodic refresh; backpressure, idempotent commits. Compare ONNX Runtime CPU/GPU on same model. TensorRT FP16/INT8 only after parity and quality measurement. Keep media private; no need to save every extracted frame.

## Release gates (proposed targets, not achieved results)

- 100% source lineage and applicable grants on emitted rows; zero structural cutoff/POV/terminal leakage on adversarial tests.
- HUD per-field: at least **99% accepted precision**, **80% visible coverage**, 500 accepted opportunities and 20 independent match groups, 95% clustered lower precision bound at least 97%.
- Item-holder joint exact: at least 97% accepted precision, 65% answerable coverage, 300 accepted and 20 independent matches. Report rare-class coverage and CI separately.
- Per event family: at least 95% precision, 65% recall, 100 gold events and 20 independent matches. Exact type, actor/operands and time bracket.
- Clock p95 anchor residual at most 250 ms on held-back anchors and validated spans; retain source time if uncertain. At least 200 unanswerability probes; zero unsupported claims target.
- Report OCR CER/exact; AP and per-slot/board occupancy; ID switches/HOTA/event timing; confidence vs coverage, reviewer throughput, actual cost/hour and matched-domain coverage. Insufficient groups or rare observations = unvalidated, not passed. Hold out transitive match/source/creator families and future patches, not random frames.

## Execution order

1. **Micro-pilot, one or two permission-cleared modern originals**: locally supplied silent 1080p+ completed games with applicable analysis rights. Test 10 minutes or one game with timed human labels, native HUD crop size and actual latency. Select 20–30 visible snapshots plus hidden/ambiguous controls; manually label stage/gold/level, shop, items and board. Do this before spending.
2. **Narrow perception pilot, 12 independent games**: subset of development in the larger cohort, with diverse creators/layouts. Automate viewport/visibility, three numbers and five-card shop; preserve v0.1 source schema. Compare candidate models like-for-like and check code/checkpoint licenses. No modern performance assumption.
3. **Temporal diagnostic (~40-match subset)** of a 50-game cohort: dense before/after windows for buy/move/equip/combine/reforge/reroll and scouting. The separate specialist split plans are alternative planning suggestions; choose one global split before fitting. Proposed 50-game program uses 30 train/8 development-calibration/7 sealed same-era/5 sealed future-era. It cannot meet the minimum 20-test-group gates; pilot only.
4. **Scale conditional on metrics** to 250, then 1,000+ games. Expand languages, rank, devices, overlays, patch canaries and hard cases. Annotation likely dominates spend. Proposed 50-game plan assumes 29.17 footage hours, ~198 person-hours, ~293 GB working+backup at 8 Mbps native + proxy. At hypothetical US$30/hour about US$5,928 labor (not a quote, not spent, not needed for first micro-pilot). Measure actual throughput before any commitment.
5. **Train offline agent model** only after trusted time/visibility evidence: retrieval/query first, supervised observable-state reconstruction second, temporal event heads on real gold third. Keep OmniGame external evaluation families separate; no published-answer leakage.

## Deliverables

| Lane | Assets |
|---|---|
| Lead | model-research/PERCEPTION.md, model and ablation plan, audit script |
| Temporal | temporal-research/TEMPORAL.md, eval plan, synthetic negative controls |
| HUD | ocr-specialist/ stage diagnostic, reproducibility and research |
| Entities | entity-recognition/ 14 task types mapped to 56 ontology IDs, resolver, 118 unresolved lookups, measured catalog collisions |
| Data | data-program/ acquisition and annotation SOP, prospective 50/250/1,000-game quotas/labor/storage calculator |
| Systems | systems/ CPU synthetic timing, scaling calculator, experiment matrix |
| Root | cloud-diagnostic/ raw OCR results and source hashes, no pixels |
| Implementation | CODEX-NEXT-PROMPT.md |

Keep the original v0.1 archive immutable. Extract this packet beside the source project; utilities with sibling-path dependencies expect folders named tft-intelligence and tft-vision-next. The separate existing-text acquisition expansion is a new workstream, not counted in this research packet.
