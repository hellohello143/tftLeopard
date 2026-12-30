# TFT visual evidence workbench

A working **offline evidence layer**, not a trained TFT observer. It turns a cleared, completed local recording into timestamped observations, source-pixel evidence and a queryable database. A calibration is specific to one exact recording. With no reviewed screen layout, the decoder emits timestamps and scene-change candidates, **not game labels**.

**Included material is an original silent geometric test scene, not gameplay.** The two shapes and counter are invented. There are zero real gameplay clips, zero TFT recognition benchmarks and zero learned model weights in this workstream. The repository's separate real reference labels are not temporal games.

## Run the complete path

Python 3.10+, NumPy, Pillow, FFmpeg/FFprobe with FFV1, and Tesseract with English data. No GPU, network, paid service or assets from Riot are required. From this directory, using fresh output names:

```bash
python ../acquisition/ingest.py --db registry.sqlite register \
  --media fixture/fixture.mkv --grant fixture/grant.json --evidence fixture/permission.txt
python pipeline.py --media fixture/fixture.mkv --registry registry.sqlite \
  --grant-id vision-fixture-grant-1 --profile fixture/calibration.json \
  --mapping fixture/mapping.json --include-fixtures --interval 0.04 --out first-run
python ../schema/tftdb.py verify first-run/release.sqlite
python ../schema/tftdb.py export first-run/release.sqlite facts
python ../schema/tftdb.py evidence first-run/release.sqlite fact "$(python -c 'import json;print(json.load(open("first-run/release.json"))["facts"][0]["id"])')"
```

The output directory holds `observations.jsonl`, `release.json`, `release.sqlite`, and `verification.json`. No video, audio or thumbnails are copied. The registry must contain a reviewed and unexpired `analyze_local` grant for the **exact media hash**, with matching family key and dataset class. Real captures require a completed game. The worker rechecks the grant and media before accepting output. This only authorizes local analysis: no training or publication occurs. Revocation blocks future processing; authorized custodians also need a purge policy for prior artifacts. The grant proof, registry and private recordings do not belong in a public repository. A capability to parse an accessible file is not permission to train on it.

The fixture is opt-in and excluded from train/dev/test. The identity marked “game” in this fixture is merely the record required by the canonical schema, not a historical TFT match. Normative fields do not assert hidden phase or outcomes.

## Source-to-evidence contract

| Layer | What is retained | What cannot be inferred |
|---|---|---|
| Container | Stream presentation timestamp integer, rational time base, source time in µs, elapsed time from first displayed PTS, decoded raster dimensions, source SHA-256 | Stream time need not equal match time. No `frame_index / nominal_fps`. |
| Sampling | First displayed frame followed by the first frame at least the requested interval after the prior sample; VFR gaps are preserved | A frame between samples is unobserved; a jump in PTS may be a cut, replay, dropped interval, not a game event. |
| View | Reviewed source-bound intervals explicitly label screen role, viewport, visibility masks; independent brightness-change candidates | Camera cuts, HUD changes and phase boundaries differ. Unknown views emit no fields; two different games cannot be stitched by shared video ID. |
| Calibrated ROI | Half-open XYXY in decoded **source pixels**, relative input viewport, no autorotation. Store a deterministic hash of `RGB:{W}x{H}:` + RGB bytes, not the crop itself | A window can be masked, absent, covered or simply not instrumented. None is evidence of an empty inventory. |
| OCR | Tesseract word scores, regex gate per field, raw text or explicit reason. Nonmatches never become zero. | Raw engine score is not model accuracy or empirical probability. Configure language and numeric vocabulary per HUD. |
| Template | Nearest licensed local icon prototype, static ROI, score from resized RGB distance, absolute and runner-up margin gates | Not a multiscale detector. Lookalike or unseen patches can score highly; candidate IDs require adjudication. |
| Sparse tracking | Same ROI and candidate at listed timestamps; closes on unknowns, gap, camera cut or view change | No causal buy/sell/equip event, persistent unit identity or continuous duration is implied. |
| Review | Source-linked manually drawn bbox and label/status, human pseudonym; first-pass label marked unadjudicated | Never treat a single reviewer label as consensus. |
| Normalization | Source and calibration hash, normalized XYXY, exact raw PTS pointer, explicit rights note, one-ms bucket around sampled instant | `perception.candidate.FIELD` describes **what the extractor produced**, not a verified gameplay fact. No game fact promotion by confidence threshold alone. |

**Clock discipline:** sample ordinals are not source frame numbers. FFMpeg's select + showinfo runs in the same filter graph, PTS is paired with lossless RGB frames, and the reader rejects missing timestamps or nonmonotonic chronology. Temporal alignment to a game is a separate reviewed mapping, confirmed affine anchors per contiguous span. For recaps, nonlinear playbacks, pauses or multi-POV switching, split spans/games; do not invent alignment. The current adapter emits **retrospective only** (no agent decision-time leak) because offline ROI review can use hindsight. A future strictly online-causal detector needs separately verified provenance and actual availability timestamps. Exact point evidence survives ms bucketing via original PTS/time base.

## Source-to-observation recipe for actual TFT

1. Authorize a source in the acquisition registry; use only completed, permission-cleared footage. Preserve match/patch/locale, source channel and screen layout version in metadata without chat, account handles or audio where unnecessary. The acquisition registry is canonical for scopes; a video URL alone is not a grant.
2. Create `calibration.json` by copying the **format**, not the geometric fixture's numbers. Set the real `asset_sha256`, `source_class:"authorized_gameplay"`, encoded dimensions, half-open segment times in microseconds from first displayed frame, opaque segment IDs and the actual viewport. Rotate/transcode only into a new, tracked source; anamorphic or cropped recordings require separately reviewed transforms. A single fixed-stage template does not support spectator sidebars, arbitrary broadcaster overlays or mobile layouts.
3. Explicitly mark occluding rectangles in **viewport** coordinates. Start with a small approved field list: stage/round indicator, gold counter, level, current HP, XP, visible shop slots. The profile grammar is strict by design: `ocr` checks per-field `pattern`, `min_score`, `lang`; `region` records bounding box and hash but abstains until a detector is installed; `template` takes candidate→local PNG mappings with `min_score` and `min_margin`. Reference art must be independently licensed and patch-specific. For actual gameplay, supply a matching template_sha256 dictionary (same candidate ID keys); the loader fails closed on a missing or mismatched digest and stores reference hashes with the observation. Masks conservatively suppress a field on **any** overlap; these are manual masks, not an automated privacy filter.
4. Configure `mapping.json` with verified patch, canonical game identity, grant family key, reviewed playback-to-game spans, source class and rights. Do not repurpose an invented sample key for a real match. Unknown-view spans retain raw timestamp rows even when no normalized game observations are emitted.
5. Run `pipeline.py` without `--include-fixtures`. Segment-level state changes and close calls belong in the review desk. Use the quality workstream for blind independent labeling, agreement and actual holdout scoring.
6. Keep data tiers separate: observation JSONL → candidate facts → human-adjudicated facts with source evidence → derived events with visible alternatives/uncertainty → agent task episodes with POV/availability and match-level splits. Do not mint a rank, exact intent, hidden RNG result, opponent action or purchase event from static board differences.

## Scene and field extraction roadmap

| Surface | Production approach | High-cost failure handling |
|---|---|---|
| Own board / scouted board | HUD anchors + explicit POV identity; fitted four-point plane with per-patch grid conventions. `board_point(corners,row,col,rows,cols,stagger)` provides projective cell centers in viewport coordinates; caller verifies axes and odd/even offset. Detect units, star marks, healthbars; link only across continuous views. | Similar skins, camera perspective, obscured bench and promotions can swap identities. Keep competing candidates and conservative track break. |
| Shop and economy | Separate shop panel and card occupancy; patch-local champion prototypes plus OCR name/price. OCR gold, XP, level, streak. Confirm before/after using visible store and board evidence. | Hidden overlay ≠ empty shop; refresh/lock, XP purchase and buying an offered unit are distinct. Never infer hidden odds or unviewed refreshed shops. |
| Items and carriers | Separate item bench, slot, tooltip and holder hypotheses; inspect exact cropped icon and patch catalog. Detect option offered vs selected. Evidence-linked before/after windows for combine/transfer/reforge. | Overlay art ≠ ownership; completed item does not reveal when/components used; disappearance ≠ unequip; consumable activation and randomized result are separate events. |
| Selection panels and augments | Versioned view detector; OCR visible choices, visible rerolls and selected card; options may be off-screen. Nearby timestamps alone do not prove selection. | Store alternatives, coordinate frames, UI language, visual IDs, cross-set aliases and unknown symbols. |
| Combat | Higher-frequency sampling within verified combat scenes, one-to-one tracking with identity gaps, health-bar deltas, observed casts, deaths, outcome UI and visual effect arcs. | HP change ≠ exact damage source or cause. Off-camera combat is unknown, damage types/procs need separate specific evidence. |
| Segmentation / broadcasts | Unlabeled cut candidates → reviewed view and per-game spans. Detect shop/planning/combat/carousel/selection/replay/lobby/external/spectator, not exclusively board vs non-board. | Preserve replays and alternate perspectives as linked source spans, never count a replay as a new game. Unknown HUD/patch/locale takes abstention path. |
| Model development | Frozen detection set by creator/game/time/patch; board/bench/shop/item macro-F1, per-unit/class AP, OCR exact match/CER, ID-switch/fragmentation, event temporal F1/range calibration, failure to abstain, slice reliability, reviewer agreement. | No calibrated model or real holdout result is shipped. Static bot/agent decision features and postgame truth must stay in different views. |

**Fast baseline limits:** global luminance-difference is a shot-change heuristic, not a calibrated segmenter. Fixed ROIs are manual, referenced by source hash; no automatic camera/view recovery, no gameplay-trained item detector and no per-unit motion/re-ID model. Unreviewed gameplay can change scale, UI skin or overlay mid-span; models should abstain rather than interpolate. The pipeline performs sequential full decode so wall-clock cost grows with footage duration even for sparse samples; distributed operation should partition by source/PTS and dedup overlapping boundaries.

## Private review desk

Open `checks/fixture-review.html` directly for a ready-to-use sample. Draw a box or enter exact XYXY, add a field/value or unknown status, assign reviewer pseudonym and export JSONL before closing. The page works without a server. **It embeds thumbnails**; do not send a real review sheet outside its authorized audience. Local preview/export:

```bash
python review.py fixture/fixture.mkv --start-us 0 --interval .04 --limit 7 \
  --allow-private-preview --out private-review.html
python tracklets.py checks/fixture-observations.jsonl --out example-chains.jsonl
```

The `review.py` low-level local tool assumes the operator already verified preview permission. For private gameplay consult the grant registry first. The HTML review desk requires an explicit output path, opt-in, bounded frame cap and no network. Outputs from this desk do not automatically enter evaluation or training. Use `../quality/reviewer.html` to adjudicate independently under the project's review policy.

## Validation and primary technical references

- `python test_vision.py`: **12** checks, including seven independent expected VFR source times, normalized-to-source boxes, missing calibration, unknown panels, overlays, sparse tracking reset and deterministic evidence hashes.
- `python test_integration.py`: **3** checks, including validating, building and querying the sibling schema, source hash/rights guards and retrospective-only machine candidates.
- `python test_grant_pipeline.py`: **1** complete acquisition→vision→database lifecycle, including excluded fixture and revoked grant denial.
- `browser_smoke.py` (optional Playwright + local Chromium): exported annotation at original PTS and bbox, navigated frames, observed **zero external network requests**.
- Fixture results: seven samples at 0, 120, 400, 600, 760, 1160 and 1360 ms; four clear OCR readings, five visible icon readings, two completely unknown frames and one masked counter. Five per-sample abstentions for the intentionally unimplemented board detector. Fifteen normalized evidence rows and five sparse candidate chains. **Not a measurement of TFT accuracy.** See `checks/`.
- [FFprobe primary documentation](https://ffmpeg.org/ffprobe.html): machine-readable stream/frame metadata. [FFmpeg select filter](https://ffmpeg.org/ffmpeg-filters.html#select_002c-aselect) and [showinfo](https://ffmpeg.org/ffmpeg-filters.html#showinfo): selection based on decoded presentation timestamps; log source PTS from the same chain rather than guessing FPS. [Tesseract CLI and TSV output](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html): OCR tokens, coordinates and engine scores. These references document software behavior, not accuracy on TFT.
