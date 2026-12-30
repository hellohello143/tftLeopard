# Codex implementation assignment: TFT Atlas vNext

Take over the existing actual TFT Atlas v0.1 code and six-specialist Vision vNext packet. Build a high-quality **post-game TFT vision pipeline** from permission-cleared footage, not a mockup, fake dataset or free-text VLM that invents gameplay. Read baseline README, AGENT_GUIDE, source manifests and vNext README. Run baseline tests and verify checksums before editing. Preserve existing evidence store, source rights registry, schemas, cutoff/POV and ambiguity semantics.

Implement independently verifiable commits. Deliver source, pinned models/weights/dependencies and license manifests, tests, local review workflow, benchmark and reproducible commands. No accuracy claim without actual independent current-set gold.

**0. Inputs.** Register a completed recording supplied with applicable rights. If none, build and test on existing fixtures, mark missing real input. Verify exact hash, source PTS and game-clock mapping. No third-party platform video/audio downloads; no live game hooks.

**1. View/geometry.** Define LayoutRouter, ViewportTransform, FieldCrop, VisibilityState, ObservationCandidate, SourcePointer. Store native raster geometry, transform version, exact crop sha, field, bbox, raw scores and top-k. Detect scene/owner/POV, letterbox/overlay, shop/bench/board landmarks, cut/replay and supported patch. Reject unknown geometry. Explicitly distinguish known empty, unknown, invisible and unreadable.

**2. OCR.** Pluggable Tesseract, tight-glyph diagnostic, Paddle PP-OCRv6 tiny/medium. Compare same native crops and blind visibility. Build fixed gold/level/stage/XP/HP test with exact accuracy, answerable coverage and incorrect accepts. Handle zero, 1/7, stage separators, localized HUD and compression. Calibrate abstention; engine confidence is not probability.

**3. Entities.** Class-agnostic RT-DETRv2/alternative detector, slot localization, geometry and native tiles. Patch/surface scoped provider identity catalog, image rights/digests. Compare masked templates and DINOv2 embeddings on separate 2D surfaces; learned gameplay appearance head after cleared labels. Never auto-merge duplicate names. Separate item holder, exact slot, bench occupancy, star glyph and body. Test entity specialist hard negatives.

**4. Temporal.** Null-aware instance/holder tracking, multiset ambiguity, scene/POV reset, births/deaths/merges, patch rules as soft evidence. Event proposal requires explicit before/after and causal cues; keep alternate explanations and time bounds. Separate retrospective decoder from causal cutoff queries. Promote only through canonical schema and evidence validation.

**5. Evaluation.** One real micro-pilot, then 12 development games within planned 50. Freeze source/match/creator groups and rights, independent hand labels, disjoint calibration, time-safe scoring. Apply vNext release gates and detailed JSON plans. Report unsupported slices/insufficient groups rather than relaxing thresholds. Measure throughput and cost; no spending without authorization.

**6. Scale.** Immutable rights registry, cache exact patch/ROI/weights/preprocessing, idempotent jobs, bounded adaptive sampling, resilient GPU fallback, atomic release manifests, JSONL+Parquet shards and deletion/revocation lineage. Benchmark CPU/GPU same model; validate before INT8 or expensive fallback.

Deliver actual commands and verified evidence, not fabricated training. Existing static and match-end references are contextual only. Once real source is present, emit actual processed records and review package. Keep pixels within grant.
