# Offline board and bench position evidence export

Joint entry point for the reviewed board mapper, candidate-only arena
registration, the full-board worker’s detector hints, the source-local Atlas
schema and the panel–body tracking adapter. All files are local. No audio,
live game process, network, or inferred timeline is used.

## Run

From this directory, with Python 3.12, NumPy, SciPy and Pillow:

```sh
OPENBLAS_NUM_THREADS=1 python -B -m unittest -v test_export_positions.py

python export_positions.py screenshot.png --private-local \
  --profile reviewed-calibration.json --body-candidates detector-candidates.json \
  --scene-evidence reviewed-scene.json --reviewed-contacts reviewed-contacts.json \
  --source-family local-source-family-key \
  --position-json positions.json --position-jsonl positions.jsonl \
  --atlas-json atlas-release.json --atlas-sqlite atlas-release.sqlite
```

Alternatively, replace `--profile` with
`--registration-reference <image> --registration-profile <profile>
--registration-landmarks <manifest> --query-viewport X0 Y0 X1 Y1` to run the
checked automatic registration on the query screen. This path cannot output
confirmed occupancy, even with reviewed query contact points.

- `--body-candidates`: exact SHA and frame dimensions in the full-board
  candidate document, half-open raw boxes, unverified bbox-bottom points.
- `--scene-evidence`: exact SHA/dims and a `fields` object. Optional `view`,
  `phase`, `owner_alignment`, and opaque `viewed_owner_id` entries carry a
  literal `value`, reviewer, `review_status:"reviewed_exact_source_pixels"`,
  an integer `bbox_xyxy_px` and a short evidence note. The exporter hashes
  each decoded RGB crop; if `roi_rgb_sha256` is present, it must match.
  A camera profile’s context flags alone are insufficient for confirmation.
- `--reviewed-contacts`: exact SHA/dims plus separate source-local
  observation IDs and a review ROI containing the point. This requires
  `review_status:"reviewed_exact_source_pixels"`, reviewer ID, explicit
  contact visibility, and independently reviewed motion/body/owner status.
  Candidate IDs cannot be silently relabeled as reviewed IDs.
- `--source-family`: caller-reviewed opaque grouping. A source family is
  not assumed to be a known match, owner or chronology.

## Output semantics

The JSONL is stable for the same inputs and has a frame record, one record
per supported projected board/bench slot, and a record per body observation.
Each record holds the exact source hash and Atlas still ID. Slot records carry
`status:"unknown"|"possible"|"confirmed"` and `occupied:null` except for a
reviewed-confirmed stationary planning contact with the correct ownership and
orientation. Missing or ambiguous evidence never implies an empty tile.
Both dragged objects and occluded ground contacts are withheld; moving
combat positions are not planning deployment. Scene and contact ROI digests,
geometry provenance and review IDs are preserved. The frame has no inferred
match ID, capture patch or timestamp.

The Atlas fragment uses existing `slot.occupied` claims with
board/bench subjects; source, still, evidence, subject and claim links are
validated. Confirmed is a local manual claim; possible is always a
non-authoritative machine candidate, and unknown is explicit. Body-box
geometry is separate from identity. Root-level frame and body geometry under
`panel_body_interface` are compatible with `panel_body_track.from_geometry`;
without separately verified patch, PTS and continuity, no temporal track or
canonical panel-derived identity is certified. No existing Atlas DB is
mutated. The optional SQLite file is a distinct sealed source-local release.

## Verification

Eight generated integration tests pass. Two exact-source current gameplay
development previews round-tripped the JSONL and Atlas SQLite, all links, and
the actual panel–body adapter. Manual path: 6 reviewed slots confirmed
(5 board, 1 bench), 6 possible and 25 unknown; registered detector-only path:
0 confirmed, 6 possible and 31 unknown. Neither admitted a machine claim
as a known Atlas fact.

A third run used a different creator and a dated 1280×720 Set 19 preview
with visible placement grid and obscured shop. Its exact patch is unverified.
First-wave frozen anchors (10 fit, 11 held back) produced 2.68 px withheld
reprojection RMSE. Matched 9/9 manual contacts (5 board, 4 bench); withheld
a dragged actor and obscured contact. Exported 37 board/bench slots,
20 observations (11 review records, 9 non-authoritative detector hints),
46 Atlas claims and 65 evidence rows. Occupancy breakdown:
9 review-confirmed, 12 possible and 16 unknown. Zero raw detector cells
were confirmed. This does not measure automatic contact or unit recognition,
whole-match accuracy, or supported shop/economy extraction.

Publish only source, generated tests and the aggregate. Keep the private
review profiles, registration templates, screenshot, JSONL, SQLite and all
per-frame claims local.
