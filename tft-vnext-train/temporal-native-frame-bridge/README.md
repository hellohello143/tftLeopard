# Native-frame review bridge

A local operator now has a path from an authorized completed video to the
temporal review planner, and back to exact annotation rasters. The previous
decoder emitted sparse observations, while the planner required an existing
timestamp index with raster hashes. This adapter reuses the exact-PTS decoder
rather than adding another approximate timestamp seek or model.

## Workflow

Install the existing vision workstream prerequisites (Python, Pillow, NumPy,
FFmpeg/FFprobe); use a private local destination and existing acquisition
registry. The registry must contain an unexpired, active grant permitting
`analyze_local` for the exact video SHA and size. Real grants cover completed
games only; generated fixtures require explicit `--include-fixtures`. These
are recorded caller permissions, not a new determination of rights.

```sh
python native_frame_bridge.py draft-index \
  --media /local/game.mkv --registry /local/grants.sqlite \
  --grant-id GAME_GRANT --out /local/draft.json

# A human reviews the timestamp index and each relevant camera/scene interval.
# Save the reviewed copy separately, and prepare a reviewed-readings receipt
# as described in ../temporal-review-brackets/README.md.
python ../temporal-review-brackets/review_brackets.py \
  /local/reviewed.json /local/reviewed-readings.json > /local/queue.json

python native_frame_bridge.py export \
  --media /local/game.mkv --registry /local/grants.sqlite \
  --grant-id GAME_GRANT --index /local/reviewed.json --queue /local/queue.json \
  --out /local/private-review
```

The draft contains exact integer displayed PTS, reduced rational time base,
native dimensions, deterministic frame IDs, and canonical encoded PPM SHA-256
per decoder output frame. It does **not** write potentially hundreds of
thousands of full rasters. Each `file` is a *prospective* filename, not an
existing asset. Human review must set `timestamp_reviewed`, an explicit
timestamp reviewer, context/interval evidence as needed by the linked planner,
and the top-level `timestamp_review_complete:true` on the reviewed copy. The
planner is development-only and will reject the unreviewed draft. Do not
fabricate review flags. The workflow does not supply a UI for the human's
timestamp/context review.

Export consumes the planner's hash-bound local review queue and reviewed index.
It redecodes on the same explicit PTS path, checks **every** decoded locator and
frame hash against the reviewed index, then writes only the requested rasters
and a local receipt. No float seek, FPS multiplication, timestamp rounding,
image resizing, inferred game clock, or filename-based event time. Output
is native RGB24 PPM with deterministic header `P6\nWIDTH HEIGHT\n255\n`.
With identical frame pixels, occurrence identity still uses frame ID and PTS,
not unique pixel digest. The planner's queue remains label-free but never
suitable for blind benchmarking.

The complete draft is compatible with the review planner's timestamp schema;
the exported subset does **not** materialize all rows for a whole-sequence
inference scheduler. This tool does not assert automatic scene or continuity
review, source authenticity beyond checked bytes, gameplay facts, ownership,
patch, model accuracy, nor unbiased annotation savings.

## Practical bounds and isolation

- Both operations verify the frozen original decoder and registry source
  dependencies, record the FFmpeg build-report digest and reject mismatching
  exporter versions. The existing decoder's `select` has a threshold
  `interval - 1e-7`; supplying `1e-9` asks it to emit all nondecreasing
  timestamps; a returned non-increasing PTS is rejected. This is an inventory
  of *decoder outputs*, not proof of packet completeness, hidden frames, or
  recovery of missing/incorrect container timestamps. No new seek/decoder.
- Bounded to 20 GiB source, 120,000 decoded frames and 64 MiB JSON. Frame
  budget exceedance rejects the whole run. Decoder native dimension bound is
  inherited. Long matches above the bounds are unsupported, not silently
  clipped. Index generation and export each decode the entire supported
  video; no claim of fast full-length performance. Lossless canonical PPM
  digests may differ from PNG or another PPM writer's exact encoded hash.
- Decoder receives a temporary, exact grant-bound byte snapshot within a
  private temp directory. Both passes duplicate the source temporarily and
  require that much free space; the temporary original copy is removed when
  work ends normally or with Python exceptions. Abrupt process death may
  leave temp scratch that must be cleaned locally. Never publish raw frames.
- Grant is checked again before producing output. Filesystem output paths
  must be new; the receipt is installed last after full successful decode
  and request validation. A filesystem failure during final installation can
  leave an incomplete private directory **without** the receipt. No existing
  path is overwritten. The destination and draft have private permissions.
  This is a local trusted-process workflow, not a hostile operating-system
  sandbox or cryptographic review attestation.

## Reproducibility

Run `python -m unittest -q` here. Six generated tests passed, including a
fresh silent FFV1 VFR video with nonzero starting PTS. Independently probed
presentation timestamps and FFmpeg native RGB bytes matched the bridge
output; actual canonical raster SHA was matched to the planner's request.
Tests also cover source/queue/row/path tampering, draft review refusal,
generated fixture opt-in, frame limit and existing-output preservation.
No gameplay, raw media, labels, weights, actual training, or real-world
runtime measurements are published.

Source dependencies at release (SHA-256; exact upstream blobs independently
fetched during review):

- `tft-intelligence/workstreams/vision/vision.py`:
  4f3972bdc3c134ac351d01d3d85bb287d25a8e2a7104934f83e7847f292199ac
- `tft-intelligence/workstreams/acquisition/ingest.py`:
  745e8beae2091ec221cce7246b5c4ae2ed31c8f85c668a863d390ed93e9599ff
- `tft-vnext-train/temporal-review-brackets/review_brackets.py`:
  ccf64c9627d19bd1029dee9cab389051d772be672235a1962dc7f55d23c52ea9
