# TFT board coordinate map

Convert a single, exact screenshot’s manually calibrated perspective board into a
queryable hex lattice, then associate measured unit ground contacts with cells.
This module performs geometry. It does not detect the grid, find reliable feet in
pixels, identify champions or determine match timestamps.

## Coordinate and evidence contract

- **Source raster:** SHA-256 of the exact input file, decoded width and height,
  and a reviewed active viewport in source pixels, excluding any letterbox.
  The same arena on a different raster is not the same calibration. CLI rehashes
  the bytes and verifies the decoded dimensions before projection.
- **Board:** columns 0–6 run screen-left to screen-right. Rows count from the
  camera-near/back edge toward the far/front edge. A planning overlay usually
  exposes 4 rows; support 8 only with anchors across that actual 8-row view.
  Set `shifted_parity` from the visible pattern. Row center separation in the
  plane is √3/2 in units of one same-row column spacing.
- **Bench:** independently reviewed visible polygons, indexed 0–8 screen-left
  to screen-right for each bench. Do not extend the board homography outside
  the grid to fabricate bench positions. A partially visible bench may omit
  slots; missing slots remain unknown.
- **Review:** fit a normalized projective homography from at least 6 distributed
  reviewed hex centers. At least 4 different withheld centers check that fit.
  Reject degenerate geometry, incorrect orientation, excessive reprojection
  error and unsupported regions. Same-raster held-back anchors are not an
  unseen-board benchmark.
- **Contact:** reviewed contact or reviewed occupied hex center is distinct from
  a body-box heuristic. For a reviewed point, use a stated source-pixel radius;
  combine it with an empirical fit/review safety margin. Bound the corresponding
  inverse-projected disk in board coordinates. If the disk crosses an edge or
  intersects another region, return hypotheses, not a snapped cell. This is an
  engineering uncertainty bound conditional on the calibration, not a score
  probability or future accuracy guarantee.
- **Perspective:** preserve `view` (own/scouted/spectator/unknown), `phase`
  (planning/combat/transition/unknown), and independently reviewed
  `owner_alignment`. No player/team from color or near/far side alone.
  Convert to owner-ranked `deployment_rc` only for a stationary reviewed unit
  on the correct four rows in planning, with ownership and alignment both
  explicitly linked. Far-side conversion requires an explicit reviewed 8-row
  180° relationship. Bench indices remain distinct.
- **Occupancy and time:** multiple incompatible stationary claims for one slot
  withhold deployment rather than choosing a winner. Unitless tiles are
  unknown, not empty. Combat contacts can provide continuous `board_plane_xy`
  and a geometric cell, never precombat deployment. Dragged, airborne and
  explicitly hidden contact points are not assigned. No screenshot-to-match
  join or clock is inferred.

## Run

Python 3.12 with NumPy and Pillow. From this directory:

```sh
OPENBLAS_NUM_THREADS=1 python -B -m unittest -v test_board_coordinates.py

python board_coordinates.py screenshot.png --private-local \
  --profile geometry.json --observations reviewed-contacts.json \
  --out positions.json

python board_coordinates.py screenshot.png --private-local \
  --profile geometry.json --detector-hints baseline-candidates.json \
  --out position-candidates.json
```

A profile contains e.g. `source_sha256`, `frame_size: [1280,720]`,
`viewport_xyxy_px`, context fields, and `board: {rows: 4, shifted_parity: 0,
anchors: [...]}`. Each anchor is
`{"role":"fit","row":0,"col":0,"px":[320,480],"evidence":"reviewed_hex_center"}`;
the coordinate values above are illustrative. Add `bench_slots` as
`{"region":"near_bench","screen_slot":0,"polygon_px":[[...],...],
"evidence":"reviewed_bench_polygon"}`. A calibration may be withheld while independently
reviewed bench polygons still work. A profile without a board does not invent one.

The reviewed observations document has `source_sha256` and `observations`. A
direct point record has `observation_id`, `point_xy_px`, `anchor_kind`,
`uncertainty_px` and `contact_visible: "yes"` (or "no"/"unknown"). Optional
`bbox_xyxy_px` is half-open source pixels; `motion_state`, `region_hint`,
`actor_kind`, and `actor_is_viewed_owner_unit` must be separately supported.
An untrusted region proposal should not set these ownership or motion flags.

Detector hints from the full-board worker can enter through
`observations_from_detector_hints` or `--detector-hints`; those candidates
can never become reviewed contacts, occupied slots, known units or
deployments. Clipped hints are withheld. Join downstream unit identity,
stage/view context and attached-item evidence by exact raster + local
observation ID, preserving their own provenance and abstentions. Only create
sequential tracks once a real video supplies stable actor evidence and
authentic presentation timestamps; a coordinate alone is not a tracked unit.

## Current verification

Two separate source groups: a current Set 19 own-board gameplay web-rendered
static still and an official staged/letterboxed Set 19 preview. Total 56
projected board hexes and 18 separately reviewed bench polygons. Against 22
visible non-fit centers, 22 nearest hex labels matched; projective RMSE was
2.01 px and 1.25 px, versus 3.49 and 2.67 px for an affine fit using the same
fit anchors. Of 14 single-review ground-contact labels, 13 exact positions
were admitted (10 board, 3 bench), one ambiguous boundary withheld, zero
incorrect accepted. Both dragged actors were withheld. The direct real
detector bridge smoke produced three candidate-only associations from five
body hints, zero review-grade cells or deployments.

Warm CPU p95 was 5.73 and 11.38 ms for full calibration+geometry+contact
assignment (100 repeats per snapshot on shared CPU). This excludes pixel
decoding, hash verification, grid/feet acquisition, detection and output
serialization. Neither result measures end-to-end, independent-match or
unhighlighted-grid accuracy. Sixteen generated regression tests cover
boundary ambiguity, synthetic 8-row perspective, fail-closed source hashes,
bench separation, collision, occlusion, combat and drag gates.

The source-free aggregate is `REAL-DIAGNOSTIC.json`. The private review pack
holds source IDs, hand coordinates and demonstrations, and is not part of this
release. Keep manually frozen calibration/check inputs and prediction output
separate. Next: automatically acquire reliable anchors and contacts from
unhighlighted real frames, then validate on independently labeled native
frames and different arenas without transferring reviewed calibration blindly.
