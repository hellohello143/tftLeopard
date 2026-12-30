# Candidate-only arena registration

A source-limited follow-on to the manually reviewed board map. Given a
previously calibrated exact screenshot and manually identified **static arena
landmarks**, register a similar camera view onto another screenshot, including
a same-aspect resized or letterboxed raster. This does not discover a new arena
or recognize a unit from pixels.

1. Confirm both encoded raster hashes, decoded dimensions, and explicit
   active viewports. Reuse no calibration simply because two filenames or
   arena names appear similar.
2. Extract local gray landmark patches from the reference and look for
   unique, confident matches in a bounded neighborhood after viewport resizing.
   No HUD, champions or VFX may act as manually declared world landmarks.
3. Fit a normalized homography using at least six distributed fit landmarks;
   require at least four separate matched check landmarks, plausible board
   coverage, and bounded reprojection and grid displacement. Fail closed if
   contention, movement, coverage or texture invalidates the camera fit.
4. Transfer the reference board hex/bench shapes and tag their evidence
   `registered_candidates_only`. Camera-near screen row and left-to-right
   screen column are geometry, not verified player orientation.
5. `occupancy_view(mapping)` emits dense board/bench entries and observation
   links with **unknown is not empty** semantics. `possible_contact` keeps
   multiple hypotheses; `reviewed_contact_without_static_occupancy` is a
   reviewed point but not an assigned precombat slot. Only the
   separate manual-calibration path can generate a `reviewed_stationary_unit`
   under its phase, ownership, and collision gates.

All photos, template ROIs, manual landmarks and per-frame results remain
local. Source-safe code ships with generated fixtures and a public aggregate.
The sampler does not access the game, network, video audio, or restricted feed.

## API

`load_reference(reference_gray, ref_sha256, calibration_profile, landmark_doc)`
requires the base module's manual calibration and one exact source raster.
Landmarks use `{"key":"bench-trim","role":"fit","xy_px":[x,y],
"patch_radius_px":13,"search_radius_px":14,
"evidence":"reviewed_static_arena_landmark"}` and must be disjoint from
the withheld `"check"` landmarks.

`register(ref, query_gray, query_sha256, explicit_query_viewport, observations)`
returns source-local geometry and optional contact candidates for the query.
Absence yields a `withheld` result. Map rows retain exact viewport and raster
provenance and contain neither match nor time. Even a separately reviewed
query ground point remains a *candidate cell* under an automatically
transferred grid. Do not pass that output off as manual target calibration.

`occupancy_view.occupancy_view(mapping)` accepts this registration result or
the manual mapper's output. Join vision identity only on the exact query SHA
plus local observation ID. Keep phase, unit origin, item holder, timestamps,
and owner orientation unknown unless separately observed. A combat point can
help track movements but is not initial deployment.

```sh
OPENBLAS_NUM_THREADS=1 python -B -m unittest -v test_arena_registration.py
python arena_registration.py --private-local \
  --reference local-ref.png --profile reviewed-reference.json --landmarks local-landmarks.json \
  --query local-query.png --query-viewport 0 0 1280 720 --out candidate-geometry.json
```

Dependencies: parent board mapper, NumPy, SciPy and Pillow. All paths refer to
local files. The checked-in generated tests do not need any external data.

## Verification

Frozen diagnostics registered **4/4** earlier, explicitly designated same-family
real Set 19 development previews with all 28 visible half-board hexes plus
9 candidate bench regions per frame. A separately hand-calibrated staged
arena registered **3/3** alternatives, including 480×360 letterboxed reference
to 1280×720 target. **0/2** unrelated, aspect-matched arena controls registered.
These are two reference families, not seven different cameras or independent
games. Withheld landmark checks span each compared frame; their reference-scale
RMSE was at most 0.15 px because these selected camera views were nearly
stationary. This is *not* evidence of exact target-hex or unit-position accuracy.
On four real earlier development stills, 45/45 coarse existing body-box centers
produced hypotheses, with zero reviewed/admitted placements. All locked later
frames were untouched. Nine generated tests cover true nonzero camera shifts,
resolution scaling, mismatches, unknown view/occupancy, and fail-closed behavior.

Warm mapping p95 on the four 1000×525 earlier gameplay derivatives was
14.85–25.53 ms (30 repetitions each), excluding file read/decode, contact
detection and reference preparation. The 1280×720 staged transfer p95 was
57.52 ms. See `REGISTRATION-DIAGNOSTIC.json` for per-case scope and limitations.
The next benchmark needs independently reviewed landmarks/board/in-motion
contacts across additional native arena cameras and true query frames.
