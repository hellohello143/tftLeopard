# Native frame export → private body-label editor intake

The exact native-video frame export workflows produce canonical PPM rasters
with source-local frame IDs and PTS. The [body label editor](../entity-localization/body-label-editor/README.md)
intentionally admits static PNG or ordinary metadata-free JPEG only. This
adapter connects them without guessing an image orientation, dropping the
original timestamp locator, or granting body-training rights.

## Use

Keep the verified native [single](../temporal-native-frame-bridge/README.md)
or [shard batch](../temporal-frame-shards/README.md) export in private local
storage. Pin the exact receipt SHA-256 from that completed export; do not
substitute a filename, edited receipt or unreviewed draft. Use the existing
acquisition registry with an active, matching local-analysis grant for the
same exact asset and dataset class. Generated fixtures require explicit
`--include-fixtures`. Supply conservative explicit creator, match and
duplicate-family group identifiers, not invented identities.

```sh
python body_intake_bridge.py \
  --receipt /local/private-review/receipt.json \
  --receipt-sha256 EXACT_COMPLETED_EXPORT_RECEIPT_SHA256 \
  --registry /local/grants.sqlite --grant-id GAME_GRANT \
  --creator CREATOR_GROUP --match MATCH_GROUP --duplicate-family FAMILY \
  --out /local/private-body-draft
```

Result:

- `images/*.png`: private lossless static native RGB PNGs, only from
  the exact requested PPM frame export, no original video copied.
- `intake.json`: created by the existing body-v2 intake, **diagnostic_only**,
  unreviewed and without training/redistribution authorization. A conservative
  video group is deterministically bound to the exact original asset SHA,
  independently of shard/export names. Other group identifiers remain
  caller-supplied.
- `source-export-receipt.json`: exact byte copy of the original pinned export
  receipt. The PPM remains in the original export.
- `link-receipt.json`: private occurrence-to-image relation pinning original
  asset, original frame ID/file/PTS/rational time base/native dimensions/PPM
  SHA, native RGB24 pixel SHA, encoded PNG SHA, matching intake source ID,
  exact intake bytes and original export receipt SHA. Source-local frame
  occurrence is distinct from exact pixel uniqueness. Repeated identical
  PPM pixels in different frame occurrences become one intake raster with
  every occurrence relation preserved; no duplicate exact body intake source.

Open the local body's `index.html`, choose this new draft and one of its
exact PNG files. Follow the existing independent body review and explicit
adjudication workflow. Preserve all private link receipts and the source
registry. The exporter does not generate a scene, actor box, identity,
coverage or empty-scene claim, and a successful editor/receipt roundtrip
does not grant permissions. Even a completed diagnostic review remains
outside the supervised splits. Separate explicit training authorization,
independent grouping, and required review/adjudication of intended
supervised partitions would be needed to create a different intake; do not
overwrite the linked draft or automatically promote it. Generated fixtures
also remain unapproved diagnostic-only drafts here.

## Integrity and boundaries

- Accept only the exact two supported private frame-export receipt schemas,
  explicit receipt SHA, exact requested frame bytes/layout and canonical
  PPM header/length. Native frame locator IDs and presentation times must be
  distinct and increasing. PPM paths must be canonical and local, not
  symlinks or aliases. Input is bounded at 10,000 occurrences, 16 Mi pixels
  per image, 64 MiB per encoded raster, 8 GiB total input and 8 GiB total
  output.
- Encode RGB PNG with explicit compression options, no resize, orientation
  metadata, alpha, EXIF, ICC, extra chunks, animation, or color transform.
  Validate PNG chunk structure/CRC and re-decode to verify exact native
  RGB24 bytes before admission. Actual encoded bytes (not just perceptual
  equality) are pinned; Pillow/zlib versions are recorded.
- Bind current active grant to the same asset and dataset class, recording
  grant ID, exact private registry-record SHA, source/family and original
  permission-proof reference/hash as **evidence only**, not body-intake
  permission. The source registry retains its original record; the helper
  does not edit it, grant extra scope, or assert this was the identical grant
  used during original export. It checks the grant/evidence again before
  installing output.
- A receipt digest is an integrity pin, not an authentic signature or
  permission determination. This step compares exact source raster bytes
  and original locators in the pinned completed export, but does not repeat
  video decode or independently authenticate its history. Use the existing
  native bridge to verify source replay. Reviewer independence and source
  group claims still require human verification.
- Install the result in a new private directory, link receipt last. A
  filesystem failure during final installation can leave an incomplete
  directory without the link receipt. No existing path is overwritten.

## Verification

`python -m unittest -q` here ran seven generated tests. An actual original
silent FFV1 nonzero-start VFR video was indexed, reviewed in generated test
inputs, and exported via **both** original single and shard-batch adapters.
Two different requested frame occurrences with identical native pixels
were deduplicated to a single PNG body intake row. Independent FFprobe and
FFmpeg corroborate native PTS/time base and exact RGB bytes across PPM/PNG.
The actual editor's Node raster header and source-match parser accepted the
PNG; generated geometry proceeded through the real Python body-review
record/merge CLIs, preserved diagnostic-only partition and unapproved
rights, and remained ineligible for supervised COCO export. Tests also
rejected mismatched receipt/asset hashes, PPM byte/path tamper, fixture
authorization absence, and existing output. All annotations in tests are
invented software fixtures, no real human review or gameplay truth.

No actual gameplay, video, private labels or model weights are distributed.
No training, detector accuracy, real-world inference or new benchmark claim.

Runtime dependencies pinned at release (SHA-256 of exact repository bytes):

- `temporal-native-frame-bridge/native_frame_bridge.py`:
  3a30c1bd9b80ed06b43f23b8d43828d8796a2e68ebd48fd0320768fe8ce595a8
- `entity-localization/body-training-contract-v2/intake.py`:
  0086ed8ffeb5c6d35df6422a75ee44f1e33b6e0c61ecc06ed2a3018716afb45a
- `entity-localization/body-training-contract-v2/contract.py`:
  7441aabe6c7dbccaaee445850321588247e13e340f5315af07a520e33c579d8f

All above paths are under `tft-vnext-train/`; they and the test-facing
frame-shards, editor geometry parser and body-review CLI files were
independently checked against existing GitHub source blobs during release.
