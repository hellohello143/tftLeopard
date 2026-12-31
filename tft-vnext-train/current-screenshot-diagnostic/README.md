# Current Set 19 visual-only diagnostic, ready for an actual user file
No new modern source is present or scored. This package is plumbing, not a
synthetic substitute. It accepts a **local authorized** short global-PC Set 19
visual input from Dec 2–31, 2026, even if the full game is not available.
No online capture, credentials, telemetry, audio fetch, training, or qualification.

## Start from one of two input types
- **Timestamped screenshots:** 2–11 ordered stills from a 10s contemplated
  one-per-second playback window. Supply requested milliseconds separately from
  independently observed displayed playback milliseconds and uncertainty
  (up to 1000ms). Only settled game imagery; skip ads/loading/ambiguous frames.
  Explicit full-screenshot player viewport coordinates and SHA-256 required.
  Repeated raster bytes preserve distinct occurrences. No PTS or continuous video
  claim. Capture-native raster is unknown even if screenshot dimensions match.
- **User-provided local silent video:** MP4/MKV/MOV/WebM with exactly one video
  stream, zero audio/other streams. Existing historical probe and exact FFmpeg
  sampler reused without reusing its historical-only release scope. Choose a
  predeclared nonnegative integral start offset within 120s, sample a maximum
  10s at 1 Hz, preserve actual container PTS/timebase. Actual presented sample
  times are not wall clock or exact game timestamps. No completed-match gate.

Use the existing modern-video intake and source consent guidance. All rights
are explicit private diagnostic only. The input date/Set/patch are source claims
unless independently evidenced; a displayed date does not establish exact build.
The code does not inspect game memory, infer purchases or interpolate states.

Manifest shape (replace every placeholder; example is fictional):
```json
{
  "scope":"current_set19_private_visual_diagnostic_v1",
  "kind":"timestamped_screenshots",
  "rights":{"authorized_local_visual_source":true,"private_diagnostic":true,"training":false,"qualifying_evaluation":false,"redistribution":false},
  "game":{"platform":"global_pc","set":19,"capture_date":"2026-12-28","patch":null,"patch_status":"unknown"},
  "declared_source_family":"anonymized-same-creator-match",
  "route":"as_delivered",
  "frames":[
    {"file":"shot0.png","sha256":"REPLACE","player_viewport_xyxy":[10,20,1290,740],"requested_playback_ms":720000,"observed_playback_ms":720000,"observed_uncertainty_ms":1000,"display_confirmed_settled":true},
    {"file":"shot1.png","sha256":"REPLACE","player_viewport_xyxy":[10,20,1290,740],"requested_playback_ms":721000,"observed_playback_ms":721000,"observed_uncertainty_ms":1000,"display_confirmed_settled":true}
  ]
}
```
For video, substitute `"kind":"video_excerpt"`, omit frames and include
`"video":{"file":"local-silent.mp4","sha256":"REPLACE","start_seconds":0}`.
Only supply actual authorized local assets. A separate video probe refuses files
with audio tracks; it does not acquire external audio then strip it.

Default exact 640 route is lowres V3.2; otherwise existing high-quality native
viewport router. Unsupported intermediate raster counts visible misses; no guessed
resize. Optional explicit predeclared `resize640_opt_in` uses pinned Pillow
Lanczos 640×360 from a complete 16:9 viewport. Manually label the actual
analysis PNG after any transform (never reuse native labels automatically).
The original viewport, full screenshot and transformed hashes are separate.

## Prepare, independently review, then one diagnostic command
```sh
D=tft-vnext-train/current-screenshot-diagnostic/diagnostic.py
python -B "$D" prepare --manifest /approved/input.json --root /approved/media --out /approved/current-samples
```
Prepare produces private PNGs, exact `samples.json`, sample SHA, and
`review-template.json`. Review actual PNGs without model output. Fill reviewer,
each field's status, value (only when readable), ROI xyxy (only when readable)
and short reason. Supported explicit nonreadable states are hidden, occluded,
unreadable, ambiguous and not_applicable. Keep the template and save reviewed
JSON separately. Freeze binds exact sample identity and visible ROI RGB hashes:
```sh
python -B "$D" freeze --directory /approved/current-samples --sample-sha SAMPLE_SHA --review /approved/manual-review.json --out /approved/frozen-review.json
```
Then **one command** runs fixed inference in a separate subprocess that never
receives the truth path and scores its exact outputs:
```sh
python -B "$D" diagnose --directory /approved/current-samples --sample-sha SAMPLE_SHA --truth /approved/frozen-review.json --truth-sha TRUTH_SHA --out /approved/current-diagnostic
```
This validates frozen review before launching, writes private predictions and
aggregate-only counts. All visible abstentions count as misses, hidden/nonreadable
candidates explicitly reported by state. Single-rater private diagnostic is
not qualification; independent dual reviews are still required for a formal
benchmark. No extrapolation from 10 seconds temporal completeness or source
independence. Single-pass timings are predecoded per-frame only, not warmed
representative throughput, and exclude capture/decoding/cropping/resizing.

The receipt tests use fictional solid-color fixtures. The runtime regression adds two
generated 640×360 canvases through the actual private prediction subprocess. It
checks that runtime helper digests agree with the published manifest, that the
prediction file is bound to the returned aggregate, and that accuracy is null
with no readable field. This is a loader/plumbing test, not evidence from
gameplay. Run from this package on the approved pinned local installation:
`python -B -m unittest -v test_diagnostic test_predict_smoke`. All generated
pixels, source manifests, labels and prediction rows are temporary and private.
