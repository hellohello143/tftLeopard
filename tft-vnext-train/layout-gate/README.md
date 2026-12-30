# Native-layout candidate gate — synthetic model experiment

This workstream trains a real compact CPU-only scikit-learn model using only original procedural scenes, with no game screenshot crops, artwork, game audio, VODs, identifiable player information, real API data or externally downloaded model weights in training or the deliverables. Synthetic frames are not real TFT footage and do not count as recorded games. This is a prototype localizer/visibility signal, not a game-state decoder, OCR model, or production-approved scene detector.

## Data and training

- 2,200 training, 440 threshold-calibration, 600 held-out synthetic stills: disjoint seeds and style family IDs, not random crops from a common recording. All share a generation program; heldout tests generalization to unseen family parameters, not real gameplay transfer.
- Original geometry: random backgrounds, tiled board-like surfaces, non-character tokens, generic text panels, digit strings, generic five-slot offers. Dark/bright palettes, native resolution/aspect variation, widescreen/shifted/mobile-like/tall/letterbox layouts, JPEG artifacts, blur, dimming, generic overlays, non-game menus and partial UI. Mobile-like is generated geometry, not verified mobile client behavior.
- Four heads: round, level, gold (visible/absent/obscured); shop (empty/partial/occupied/absent/obscured). Empty means the renderer intentionally drew five visible unfilled slots; absent and obscured carry no known slots. Partial means synthetic mixed filled/unfilled slots, not partially obscured.
- Spatial color/edge feature pyramid, ExtraTrees classification and separate normalized candidate-box regressor per field. No OCR values or game semantics output. Box regressor learns target geometry even when classifier withholds; debug-only candidate placement cannot be treated as active ROI.
- Validation-only visibility thresholds maximize correct accepted visible fields subject to <=1% empirical hidden/obscured false-acceptance and >=20 accepted candidates; if unreachable with a threshold <1.0, head withholds. Shop occupancy candidates additionally need >=98% validation precision over at least 20 candidates. These are empirical policy choices, not guaranteed error bounds. Never infer final empty slots from a hidden/absent/uncertain shop. accepted_game_state always null. Scores are synthetic-domain candidate scores, not calibrated real-world probabilities.

## Artifacts and reproducibility

- render.py, sample.schema.json, samples.jsonl: independently reconstruct each frame from split/index/seed and renderer version; manifest contains sample hashes from raw RGB bytes, boxes, visibility, slot truth, layout/quality, overlay masks, no real clip references.
- model.py, train.py, layout-gate.joblib, manifest.json: exact model training recipe and learned weights with checksum and library versions. Fit on synthetic train only; select thresholds on synthetic val only; freeze weight hash before heldout and historical evaluation.
- synthetic-results.json, synthetic-frame-results.jsonl: heldout synthetic counts, confusion matrices, by-layout/by-quality summaries and per-frame results, along with calibration metrics. Data are not game counts.
- historical.py, historical-results.json: read existing 12 local, source-hash-verified historical diagnostics only; no raw historical pixels copied into this folder. Manual text-target annotations cover 36 stage/level/gold opportunities, not exhaustive visibility masks. Null means manual target unsupported or unreadable, not proven absence. Real-data comparison is diagnostic only: tiny public historical square frames, unknown match families, no current native player footage. No historical shop or scene labels; shop predictions are recorded as unscored, not measured accuracy.
- baseline.py, baseline-results.json: always-visible baseline and fixed median synthetic train ROI, compared with learned proposal geometry.
- test_gate.py: reproducibility, disjoint seeds/families, schema/manifest, visibility/empty separation, historical frozen weights.
- infer.py: run one image from an authorized local source; output candidate proposals, never a validated game-state field.

Run from this folder using pinned environment (requirements.txt; see manifest for recorded versions). Existing frozen model checksum checks run before loading. **Python joblib serialization is executable; never load untrusted substitutes.**

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
    python train.py
    python historical.py --diagnostics ../../tft-cloud-test
    python baseline.py
    python -m unittest -v test_gate.py
    python infer.py /path/to/your-authorized-image.png

Training is single-threaded. No synthetic image files are packaged; regenerate from sample metadata. Historical evaluation expects exact previously stored source bytes and manual readback files; if absent, it cannot be rerun against them. Reported historical JSON includes source IDs/hashes and predictions, not pixels or player IDs.

## Safety and integration

Use as one optional, noisy proposal source in offline completed-game analysis. Never use candidate visibility alone to bypass existing OCR abstention or ownership/POV checks. Never convert withheld or missing fields to zero, empty, or absent. Proposals must be corroborated by layout anchors and an independently representative, permission-cleared native screenshot/video validation dataset. Current implementation does not recover real shop slot occupancy, precise text boxes, player identity, patch, orientation, or temporal state. Existing historical OCR benchmark targets text readbacks, not exact panel boundaries, so localization IoU is only a diagnostic across differing annotation extents. Do not substitute a strong synthetic benchmark for a native target-patch gold set.

## Recorded benchmark results

Frozen first-stage model trained in approximately 167 seconds on one CPU worker. On the 600 independent generated test frames:

| target | true-visible | accepted correctly visible | hidden/obscured false accept | mean proposal IoU vs fixed prior |
|---|---:|---:|---:|---|
| round | 459 | 244 | 0 / 141 | 0.674 vs 0.249 |
| level | 437 | 36 | 0 / 163 | 0.614 vs 0.167 |
| gold | 436 | 0 | 0 / 164 | 0.609 vs 0.209 |
| shop | 356 | 206 | 2 / 244 | 0.939 vs 0.701 |

IoU averages include all debug proposals on visible synthetic labels, not only accepted ones. Among 197 shop occupancy candidates, 188 had the correct synthetic occupancy state (95.4%); no hidden/obscured input was called empty in the synthetic test, but two were falsely accepted visible. The gold head deliberately withholds because no threshold met the validation target. Level recall is very low despite the conservative threshold. Synthetic result demonstrates geometry learning and selective behavior, not broad model reliability.

**Historical transfer fails.** Frozen model withheld all 36 historical text target opportunities, including all 32 manually readable targets; both six-frame partitions had 0/16 readable accepted, 2/2 unsupported withheld. No accepted field and no IoU≥0.5 on any of the 32 readable manual text ROIs. Always-withhold baseline is equivalent on this tiny diagnostic; always-visible baseline accepts all 32 readable and all 4 unsupported. Do not deploy this model as a real visibility gate, and do not claim improvement over historical OCR. Recorded shop outputs remain unscored. The direct comparison indicates a major domain shift and points to permission-cleared native, current-patch annotated selections as the next training requirement.

## Second experimental arm: local-region refinement

The first model’s low synthetic level/gold coverage motivated a regional classifier around frozen localizer proposals, rather than more global trees. The historical transfer failure had already been observed before the second arm; therefore its historical replay is explicitly exploratory, not a fresh independent real benchmark. No historical pixels, annotations, thresholds or coordinates are used for fitting or calibration.

regional.py creates a completely fresh 2,500-frame synthetic cohort: 1,600 regional training / 400 calibration / 500 test, independent seed ranges and style families from the first arm and one another. Frozen first-stage localizers generate out-of-sample boxes for all of these scenes. The regional heads learn normalized luminance/saturation/gradient features in three surrounding windows and the frozen global classifier’s score vector. They add no new localizer coordinates. Model weights in regional/regional-gate.joblib depend on the original hash-bound layout-gate.joblib. All threshold rules are identical to the first stage but calibrated only on the new synthetic calibration split.

On the **same 500 previously unseen generated scenes**:

| target | manual synthetic visible | global correct accepted | regional correct accepted | global hidden false accept | regional hidden false accept |
|---|---:|---:|---:|---:|---:|
| round |396|223|384|2/104|0/104|
| level |378|23|302|0/122|0/122|
| gold |358|0|341|0/142|7/142|
| shop |298|194|245|1/202|0/202|

Shop occupancy candidate correctness improves from 175/185 (94.6%) to 244/244 (100%) on this synthetic test; neither sample is evidence of real shop accuracy. Gold fails the hidden false-acceptance target (7/142 = 4.93% despite qualifying on synthetic calibration), so is still not ready as a visibility gate. Among regional correctly accepted visible proposals, IoU≥0.5 holds for 343 round, 274 level, 262 gold, and 245 shop. These are synthetic panel boxes, not OCR text crop accuracy.

Exploratory historical replay still fails transfer: 1/32 visible target accepted, 0/4 manually unsupported targets accepted, 31/32 readable withheld. Only 1/16 readable in the unused historical subset is a proposal; the accepted box has IoU below 0.5 with the manual text region. Same frozen box regressor means all diagnostic ROI comparisons remain unchanged. Do not advertise this as improved actual HUD extraction.

Regional artifacts are in regional/; scripts regional.py, regional_eval.py, regional_test.py and resolution_stress.py live here. The new training stage is optional: execute python regional.py after base training, followed by python regional_eval.py --diagnostics ../../tft-cloud-test. Both arm weights are local Python serialized models, must be checked against their manifests and must not be loaded from untrusted sources. The ten combined unit tests validate schema, split separation, integrity, inference abstention semantics and frozen historical scope. No model is production approved.

Shared CPU timing on 25 generated frames after warm-up, excluding render/decode/model load/downstream OCR: first arm median 64.0 ms (p95 138.4 ms); regional median 112.6 ms (p95 349.5 ms). This is a diagnostic timing sample under shared CPU contention, not a video pipeline throughput benchmark. Raw byte sizes: base weights ~19.8 MB, regional refinement ~3.8 MB. In a future system, batch or sparsely invoke the expensive regional arm around scene/UI transitions; avoid claiming guaranteed frame rate.

### Independent native-size stress

After both weights and thresholds were frozen, 100 further original scenes (20 each at 1920×1080, 2560×1440, 1600×900, 1280×1024, 1080×1920) were rendered **at those dimensions** rather than upscaling earlier samples. They use fresh seeds 700000–700099, style families 88–95, no game imagery or real device captures.

| target | true visible | global correct accept | regional correct accept | hidden false accepts (each model) |
|---|---:|---:|---:|---:|
| round |76|46|74|0/24|
| level |69|6|63|0/31|
| gold |73|0|71|0/27|
| shop |64|48|56|0/36|

Regional synthetic shop occupancy candidate 56/56 exact; both models have 0 hidden false accepts in this small stress sample. This does not erase the seven hidden gold false accepts on the 500-frame synthetic regional test, nor the almost-zero historical transfer. File regional/native-stress.json includes every candidate, source generation identity, source hash, native dimensions, per-resolution metrics and summary. To replay: python resolution_stress.py. Total independently generated synthetic scenes consumed by this lane: 3,240 + 2,500 + 100 = 5,840; trained-on distinct scenes 2,200 + 1,600 = 3,800. No real game training images or complete games added.

## Recommendation and decision gate

Keep the learned weights and synthetic corpus recipe as explicitly experimental development artifacts. Do not add either visibility classifier to the normal game's accepted outputs: first collect consented original native screenshots/video over varied UI states, label real visibility, shop emptiness and bounding regions independently, define held-out match/creator/patch partitions, and replace or fine-tune on this actual target domain. The most advantageous proven change in this lane is regional synthetic refinement and learned geometric localization; the most useful negative finding is that these improvements do not transfer reliably to the 12 historical diagnostics.
