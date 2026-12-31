# Benchmark notes

The public results identify the corpus, denominator, baseline and experimental candidate. Do not combine synthetic and real-image accuracy, nor treat a seen-development rerun as a held-out validation.

## Real historical still adaptation

Seven held-out RF100 legacy source screenshots were distinct by exact source hash and filename-date partition. Training, calibration and test groups contained 35, seven and seven source images respectively. Unknown match/creator identity prevents a game-independent validation claim.

| Task | Frozen baseline | Candidate | Interpretation |
|---|---:|---:|---|
| OCR correct visible fields | 17/21 | 20/21 | Zero wrong accepts, no hidden fields in test |
| Entity body F1 | .404 | .606 | Source-reference relative IoU≥.50; 48 boxes |
| HUD text ROI localization | 19/21 fixed; 0/21 synthetic gate | 21/21 | Local geometry on old square-resized images |
| Known identity top-1 | 12/19 retrieval | 14/19 logistic | Oracle crops only; both accept zero final identities |

Sources: [OCR report](../tft-public-footage/training/PUBLIC-SAFE-aggregate-report.md), [entity adaptation](../tft-public-footage/rf100-real-training/entity-adaptation/PUBLIC-README.md), [HUD gate](../tft-public-footage/hud-localizer/README.md), [identity adaptation](../tft-public-footage/rf100-real-training/identity-adaptation/PUBLIC-README.md).

The OCR experiment retained a fixed prior operating score. The strict calibration attempt accepted no held-out fields. The entity adaptation matched 40/48 labels at IoU .50 but only 7/48 at IoU .75; labels may not cover all real entities. Open-set identity coverage remains zero because calibration support is insufficient. These limitations are as important as the favorable metrics.

## Full-frame HUD engineering replay

The [scene router](../tft-public-footage/scene-router/README.md) routed seven of seven examined historical square HUD images and 11 of 12 older diagnostics (one abstention). Scene routing, ROI localization and OCR together read 20 of 21 fields correctly on the same seven already examined images. Across 56 warmed repeats median latency was 26.1 ms, p95 46.9 ms, with no entity model or video decode. This 95.2% preliminary score is not an independent current-patch benchmark.

## Native 720p latency and data preparation

The opt-in [exact-geometry HUD experiment](../tft-public-footage/native-direct/exact-geometry-quantiles-v1/README.md) improved warm full-frame CPU p95 from 78.448 to 51.072 ms and 72.180 to 50.587 ms in two paired runs on the same three retained 1280×720 development stills. All non-timing outputs were identical; decoding and process startup were excluded. An independent reviewer replicated the exact-output improvement. This is not a new accuracy result or a qualifying cohort.

The [single-pass body-split intake](../tft-vnext-train/entity-localization/body-intake-fast-v21/README.md) reduced generated-fixture preparation time from 1.528 to 0.462 seconds on 600 images, with byte-identical splits and receipts. It reduces data-preparation overhead, not inference latency. The [offline temporal review planner](../tft-vnext-train/temporal-review-brackets/README.md) uses actual frame timestamps to narrow contrasting reviewed readings without asserting exact event times. Its generated tests verify software behavior, not annotation savings on gameplay.

For the same opt-in backend on one retained 2560×1440 diagnostic, [regional viewport normalization](../tft-public-footage/native-direct/exact-viewport-bands-v1/README.md) reduces median latency from roughly 112 to 71–73 ms while preserving the same normalized 1280×720 pixels and all non-timing outputs. The independent reviewer measured median 111.2→75.0 ms and p95 149.6→114.2 ms. This single-image scope does not qualify the accuracy/latency gate. The [body-only review receipt contract](../tft-vnext-train/entity-localization/body-review-receipts/README.md) and [native video-to-review frame bridge](../tft-vnext-train/temporal-native-frame-bridge/README.md) close annotation and exact-timestamp extraction gaps; tests use generated fixtures, not real reviewer or gameplay performance.

The optional [frame-local OCR memoization experiment](../tft-public-footage/native-direct/exact-frame-ocr-cache-v1/README.md) retained identical non-timing outputs on seven previously examined 640×360 stills and reduced 558 logical OCR reads to 390 physical executions in each paired run. Only one recovery-heavy still had repeated inputs; the other six saw overhead, so this is not a general speed promotion. The [offline body editor](../tft-vnext-train/entity-localization/body-label-editor/README.md) produces geometry-only draft labels (14 Node tests and a generated receipt roundtrip passed; browser harness not executed). [Bounded frame-index shards](../tft-vnext-train/temporal-frame-shards/README.md) allow longer completed-video indexing without one monolithic JSON and preserve exact timestamp/source checks; tested on generated VFR only.

The [recovery-only memoization experiment](../tft-public-footage/native-direct/exact-recovery-ocr-cache-v1/README.md) was **rejected**: late activation recovered only 84 of 168 all-frame hits and showed no consistent speed advantage. Original default and opt-in all-frame experiment are unchanged. The [native PPM-to-PNG body-intake bridge](../tft-vnext-train/temporal-body-intake/README.md) connects source-bound frame extraction to the offline label editor with exact native pixel parity and retained occurrence/PTS evidence. Seven generated tests exercised both export paths, editor source parsing and review receipt CLIs; output remains unapproved diagnostic-only. Browser interaction and actual gameplay training remain unverified.

Two [spatial reranking](../tft-vnext-train/entity-localization/spatial-rank-audit/README.md) and [radial center proposals](../tft-vnext-train/entity-localization/radial-anchor-audit/README.md) experiments were rejected on the same ten retained partial-label diagnostics. With 16 proposals, varied-arena reviewed body matches regressed 13→11/58 in both. Even the unbudgeted union covered only 25/58 references with 393 hypotheses; source-diverse exhaustive body labels remain the priority. The [third OCR view audit](../tft-public-footage/native-direct/level-third-view-audit/README.md) found no changed output over 210 correlated old or generated inputs, despite 31 extra reads. The next bottleneck is lexical recognition/row proposal coverage, not another OCR view. Defaults remain unchanged.

The [terminal roster audit](../tft-vnext-train/terminal-roster-audit/README.md) compares a separately linked results-screen review with terminal API evidence without promoting ambiguous candidates; generated matching tests passed. The [metadata preflight](../tft-vision-next/text-stockpile/agent-preflight/README.md) tested 48 predefined decisions across four historical export schemas without reading gameplay rows. [Local capability discovery](../tft-intelligence/tool-discovery/README.md) indexes 11 workflows and pins 25 source/docs files, never executes tools. See [general computer vision research](../tft-progress/general-vision-research-2026-12-31/README.md) for ranked research hypotheses, not performance results.

The [center-stride feasibility audit](../tft-vnext-train/entity-localization/body-center-stride-audit/README.md) found no collisions at strides 4, 8 or 16 across 108 selected old body references; small/crowded coverage is insufficient. The [static anchor profile comparison](../tft-vnext-train/entity-localization/body-anchor-profile-audit/README.md) found the compact predeclared profile fits 78/108 reviewed boxes at IoU≥.50 versus 68/108 baseline, with 40% fewer anchors. This is geometry-only, not detection accuracy or trained model promotion. [Body-review triage](../tft-vnext-train/entity-localization/body-review-triage/README.md) prioritizes approved, source-balanced review requests without inventing labels or changing splits.

The [multilingual lexical oracle audit](../tft-public-footage/native-direct/level-lexical-oracle-audit/README.md) isolated generated Japanese label representation and row geometry; the tiny reader had 0/36 oracle lexical successes, the medium reader 36/36 oracle and 26/36 actual row proposals, with all 80 negative lexical controls withheld by both. Medium triple-crop median ≈208–210 ms is not deployable at the full-frame target. These generated controls do not establish global real-language accuracy.

The [track-link audit](../tft-vnext-train/temporal-track-audit/README.md), [paired dependence-component evaluation](../tft-vnext-train/paired-component-audit/README.md), [Atlas field availability](../tft-intelligence/workstreams/schema/field-availability/README.md) and [source-only release preflight](../tft-intelligence/release-preflight/README.md) add explicit review and provenance checks without changing the authoritative model or benchmark. See [general evaluation/VLM research](../tft-progress/general-vision-research-2026-12-31/EVALUATION-AND-VLM.md) for research hypotheses only.

The optional [compact-anchor supervised ablation](../tft-vnext-train/entity-localization/supervised-body-anchor-ablation/README.md) now runs fresh original/compact initialization, CPU optimizer step, strict checkpoint reload, calibration and locked software checks on six generated frames per arm. It rejects cross-profile artifacts, retains the original default and is not real training evidence. The [PP-OCRv5 mobile generated oracle audit](../tft-public-footage/native-direct/level-ppv5-mobile-audit/README.md) compares the official exactly pinned recognition checkpoint (not distributed): Japanese 20/36 versus tiny 0/36, with all 80 negative controls withheld; compact three-view crop median ≈40 ms, not full-frame inference. English and Traditional Chinese tradeoffs prevent general promotion. The [partial-region detection audit](../tft-vnext-train/entity-localization/partial-region-detection-audit/README.md) distinguishes exhaustive-scope false positives from unresolved unreviewed proposals; generated tests do not establish precision on gameplay. [Release verifier v2](../tft-intelligence/release-preflight-v2/README.md) checks source manifests and explicitly reviewed protocol locks without reading private ledgers or external runtime fonts. The [general vision decision matrix](../tft-progress/general-vision-research-2026-12-31/DECISION-MATRIX.md) consolidates research priorities and prerequisites.

For reproduction of the historical V1/V2 generated runner tests without replacing current QA source, use [historical HUD fixture replay](../tft-progress/historical-hud-replay/README.md). V2.2 remains the qualification protocol.

## Historical diagnostic and synthetic experiments

Earlier diagnostic images were used to investigate OCR, layout and score calibration. They must not be treated as independently sampled test games. The originally synthetic-only sequence, entity, layout and temporal models are separately documented.

- [Benchmark harness and historical screenshot protocol](../tft-vnext-train/benchmark/README.md)
- [Layout gate](../tft-vnext-train/layout-gate/README.md)
- [Sequence OCR](../tft-vnext-train/sequence-ocr/README.md)
- [Entity localization](../tft-vnext-train/entity-localization/README.md)
- [Temporal filter](../tft-vnext-train/temporal-filter/README.md) and [gap-aware v2](../tft-vnext-train/temporal-gap-v2/README.md): 432,808 procedural candidate rows; unseen hard-family accepted precision/coverage 88.78%/9.92% baseline, 92.14%/9.41% gap-aware, 96.42%/4.44% high filter. No outputs during missing OCR (7,307 opportunities) or masks. These are synthetic results, not video claims.
- [External OCR reuse audit](../tft-public-footage/ocr-reuse-report/REUSE-REPORT.md)

Private exact-source data, row labels, per-source predictions and derived real-data weight artifacts are omitted from public release. Review the [release inventory](../PUBLIC_RELEASE.md) before attempting reproduction.

## What counts as a promotion gate?

A production claim will require authorized, representative native video held out by match, creator/source and patch family. Resolve uploader, actual player, match/session, VOD and clip-parent ancestry before freezing; exclude entire connected groups with any prior training, adaptation, development or threshold-fitting exposure. An unresolved relationship stays diagnostic, even if exact source IDs differ. See the [cross-cohort source audit](../tft-vnext-train/modern-global-acquisition/cross-cohort-source-audit-2026-12-30.json). Report per-field visible coverage, wrong accepted values, hidden false accepts, abstention, calibration risk, and evidence trace completeness. Entity boxes and identities require separate metrics, unknown classes and adjudication. Temporal state must not leak future observations into causal records.

The current prospective qualification protocol is [local HUD benchmark V2.2](../tft-progress/LOCAL-HUD-BENCHMARK-V2.2.md), with exact dependency pins, independent source and model lineage review, reviewer-consensus ROI scoring, and an independently attested separation of predictions from truth. Its [standalone qualification checker](../tft-progress/evaluate_gate_v22.py) rejects older aggregate schemas. The runner has passed generated software fixtures only; no real cohort has qualified under it. Historical V1/V2 source pins remain unchanged.

Zero wrong accepts on a tiny sample does not prove a low error probability. Keep synthetic and development metrics clearly separate from prospective tests. The [experiment ledger](../tft-progress/EXPERIMENT_LEDGER.md) records both gains and failure modes.
