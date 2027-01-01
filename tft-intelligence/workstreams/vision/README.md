# TFT visual evidence workbench

A working **offline evidence layer**, not a trained TFT observer. It turns a cleared, completed local recording into timestamped observations, source-pixel evidence and a queryable database. A calibration is specific to one exact recording. With no reviewed screen layout, the decoder emits timestamps and scene-change candidates, **not game labels**.

The demo creates an original silent scene with shapes and a counter. Use it to check timestamp alignment, masking and evidence retrieval. Measuring TFT recognition accuracy requires separately reviewed gameplay.

## Run the complete path

Use Python 3.12 with NumPy and Pillow from the repository's `requirements-public.txt`. On Ubuntu or Debian, install FFmpeg with FFprobe, Tesseract with English data and the DejaVu fonts. Run these commands from this directory with a fresh output name.

```sh
sudo apt-get install -y ffmpeg tesseract-ocr tesseract-ocr-eng fonts-dejavu-core
python replay_demo.py --out demo-run
python ../schema/tftdb.py verify demo-run/results/release.sqlite
python ../schema/tftdb.py verify-sources demo-run/results/release.json --root demo-run
python ../schema/tftdb.py export demo-run/results/release.sqlite facts
```

The demo prints a timeline. Without `--out`, it removes the temporary files when it exits. It accepts no external recordings and requires no downloads after setup.

| Inside `demo-run/` | What to inspect |
| --- | --- |
| `fixture/` | Generated clip, expected readings, templates, exact source calibration, clock mapping and synthetic grant |
| `registry.sqlite` | Local registration for that clip |
| `results/observations.jsonl` | Seven displayed timestamps, source regions, raw readings and reasons for withholding values |
| `results/tracklets.jsonl` | Five chains of observations with consistent values and screen regions |
| `results/release.json` and `results/release.sqlite` | Fifteen normalized records and their evidence pointers |
| `results/verification.json` | Integrity checks and record counts |

## Calibrate a board, items and HUD text

Run `python calibration_demo.py --out calibration-run` to compare two readers on the same generated clip. The expected icon box starts four pixels left of the rendered icon. With a 0.99 similarity threshold the fixed reader withholds all five visible icons. A five-pixel search recovers all five exact boxes and IDs. Inspect `calibration-run/fixture/calibration.json` for a working profile and `results/observations.jsonl` under the same run for the pixel coordinates.

The three options below work independently. Place `board_grid` beside `fields` in one reviewed segment. These example coordinates illustrate the format. Calibrate them to your own viewport before use.

```json
{
  "board_grid": {
    "prefix": "board",
    "corners": [[0.24, 0.32], [0.76, 0.32], [0.87, 0.74], [0.13, 0.74]],
    "rows": 4, "cols": 7, "stagger": 0.5,
    "cell_size": [0.7, 0.7]
  },
  "fields": [
    {
      "field": "economy.gold", "kind": "ocr", "preprocess": "hud",
      "rect": [0.46, 0.79, 0.53, 0.83], "pattern": "[0-9]{1,3}", "min_score": 0.7
    },
    {
      "field": "item.slot0", "kind": "template",
      "rect": [0.08, 0.55, 0.11, 0.60], "search_radius_px": 4,
      "templates": {"component_a": "icons/component_a.png"},
      "template_sha256": {"component_a": "REPLACE_WITH_SHA256_OF_LOCAL_PNG"},
      "min_score": 0.97, "min_margin": 0.04
    }
  ]
}
```

**Board.** Supply corners clockwise from top left in viewport fractions. Odd rows shift right by `stagger` cells. Each inner rectangle projects through the same perspective transform. The default grid emits `board.r0.c0` through `board.r3.c6` with source-pixel boxes and crop hashes. Geometry alone leaves every value unknown. To compare a small, reviewed set of local references at every cell, set `board_grid.extractor` to a template configuration without `field` or `rect`. The shared references are decoded once per profile.

**Items.** A radius of zero keeps fixed-crop matching. A radius of 1 to 12 searches integer offsets in source pixels at the calibrated size. Search uses mean absolute RGB error at that size. Keep reference lists small and tune thresholds separately from the fixed 32×32 reader. If the search window crosses the viewport or a mask, the reader abstains. A flat crop or tied IDs cannot establish identity. The release preserves the search window and winning crop with separate pixel hashes. A match says nothing about the item's holder or when it was equipped.

**HUD.** The default OCR path is unchanged. With `preprocess` set to `hud`, the reader also normalizes a high-contrast channel and corrects light-on-dark polarity. Both paths use the configured grammar and score threshold. Conflicting accepted readings become ambiguous. A blank crop stays unknown, while a legible zero remains a value. The extra OCR pass can increase runtime.

## Using private recordings

The registry must contain a reviewed and unexpired `analyze_local` grant for the **exact media hash**, with matching family key and dataset class. Real captures require a completed game. The worker rechecks the grant and media before accepting output. This only authorizes local analysis: no training or publication occurs. Revocation blocks future processing; authorized custodians also need a purge policy for prior artifacts. The grant proof, registry and private recordings do not belong in a public repository. A capability to parse an accessible file is not permission to train on it.

The fixture is opt-in and excluded from train/dev/test. The identity marked “game” in this fixture is merely the record required by the canonical schema, not a historical TFT match. Normative fields do not assert hidden phase or outcomes.

## Source-to-evidence contract

| Layer | What is retained | What cannot be inferred |
|---|---|---|
| Container | Stream presentation timestamp integer, rational time base, source time in µs, elapsed time from first displayed PTS, decoded raster dimensions, source SHA-256 | Stream time need not equal match time. No `frame_index / nominal_fps`. |
| Sampling | First displayed frame followed by the first frame at least the requested interval after the prior sample; VFR gaps are preserved | A frame between samples is unobserved; a jump in PTS may be a cut, replay, dropped interval, not a game event. |
| View | Reviewed source-bound intervals explicitly label screen role, viewport, visibility masks; independent brightness-change candidates | Camera cuts, HUD changes and phase boundaries differ. Unknown views emit no fields; two different games cannot be stitched by shared video ID. |
| Calibrated ROI | Half-open XYXY in decoded **source pixels**, relative input viewport, no autorotation. Store a deterministic hash of `RGB:{W}x{H}:` + RGB bytes, not the crop itself | A window can be masked, absent, covered or simply not instrumented. None is evidence of an empty inventory. |
| OCR | Tesseract word scores, regex gate per field, raw text or explicit reason. Nonmatches never become zero. | Raw engine score is not model accuracy or empirical probability. Configure language and numeric vocabulary per HUD. |
| Template | Local icon references, fixed or bounded position search, RGB similarity and runner-up margin | Not a multiscale detector. Lookalike or unseen patches can score highly; candidate IDs require adjudication. |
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

**Fast baseline limits:** global luminance-difference is a shot-change heuristic, not a calibrated segmenter. Initial regions and board corners are calibrated manually and bound to the source hash. There is no automatic camera/view recovery, no gameplay-trained item detector and no per-unit motion/re-ID model. Unreviewed gameplay can change scale, UI skin or overlay mid-span; models should abstain rather than interpolate. The pipeline performs sequential full decode so wall-clock cost grows with footage duration even for sparse samples; distributed operation should partition by source/PTS and dedup overlapping boundaries.

## Inspect a track

Each row in `results/tracklets.jsonl` contains the timestamps and crop hashes that support one chain. The counter is covered at 760 ms. The square remains visible. A changed screen region, missing reading, changed value, camera cut or view change closes the chain. Changes of declared source class or calibration SHA also close the chain; absent/null calibration is an unknown legacy context, not verified provenance. Timestamps must increase per asset even when assets are interleaved. Tracklet IDs are run-local evidence identifiers, not calibration or content hashes; separate streams may reuse IDs. To try a shorter gap limit, run the following in this directory.

```sh
python tracklets.py demo-run/results/observations.jsonl --max-gap-us 150000 --out short-chains.jsonl
```

## Validation and primary technical references

```sh
python -m unittest test_vision test_integration test_grant_pipeline
python -m unittest test_board_grid test_icon_search test_hud_ocr test_calibrated_fields test_calibration_demo
```

These tests generate fresh inputs, check source times and pixel coordinates, verify database lookups, and confirm that revocation blocks a second run. The expected observations include four clear counter readings, five shape readings, one covered counter and five board regions without an installed detector. Two unknown views have no observations.

- [FFprobe primary documentation](https://ffmpeg.org/ffprobe.html): machine-readable stream/frame metadata. [FFmpeg select filter](https://ffmpeg.org/ffmpeg-filters.html#select_002c-aselect) and [showinfo](https://ffmpeg.org/ffmpeg-filters.html#showinfo): selection based on decoded presentation timestamps; log source PTS from the same chain rather than guessing FPS. [Tesseract CLI and TSV output](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html): OCR tokens, coordinates and engine scores. These references document software behavior, not accuracy on TFT.

## Score a reviewed replay

For pale digits on a dark panel, set the OCR field's `preprocess` to `hud_light`. The filter checks for bright, low-saturation text before suppressing colored highlights. A crop without enough evidence returns `light_text_not_supported`. Masks take precedence. The [two-recording comparison](../../../docs/PLAYBACK.md) shows why this setting is opt-in.

Each call to `decode` can reuse up to 128 successful OCR readings. Reuse requires an exact RGB digest, crop size and field configuration match. The cache lives only for that decode. Pass `cache_entries=0` to disable it.

From this directory, pair a decoder output with your own reviewed labels.

```sh
python hud_score.py run/results/observations.jsonl reviewed.json
```

Replace the example hash, timestamps and field names with the ones in your run. Include every sample in order, even if the view is unknown. Each sample must label every requested field.

```json
{
  "asset_sha256": "REPLACE_WITH_64_LOWERCASE_HEX_DIGITS",
  "fields": ["stage", "level", "gold"],
  "samples": [
    {"pts": 0, "time_base": "1/1000", "labels": {"stage": "2-1", "level": "3", "gold": "0"}},
    {"pts": 500, "time_base": "1/1000", "labels": {"stage": "2-1", "level": null, "gold": {"unknown": true}}}
  ]
}
```

Use strings for visible text, `null` for hidden fields and `{"unknown": true}` for unreadable evidence. The scorer requires matching source hashes and exact `pts` and `time_base` pairs. A missing reading for visible text counts as withheld. A prediction on a hidden field counts as a false accept. Unreadable labels are counted separately. The JSON report includes per-field totals and SHA-256 digests for both inputs.

```sh
python -m unittest test_hud_score test_hud_ocr test_ocr_cache
```
