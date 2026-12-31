# Bounded draft shards and batched review export

The original [native frame bridge](../temporal-native-frame-bridge/README.md)
supports up to 120,000 frames in a single JSON index. A nominal 45-minute
60 fps recording has about 162,000 frames; this is arithmetic, not a measured
game or FPS assumption in the software. The additive shard adapter keeps the
same exact PTS, grant, decoder and canonical PPM contract, but streams
bounded index files instead of holding the full session index in memory.

## Use after a completed, authorized game

The existing acquisition registry must have an active exact-video
`analyze_local` grant. Generated fixtures require `--include-fixtures`.
Keep the original video, registry, all indices, queues, and exported rasters
private and local.

```sh
python frame_shards.py draft-shards \
  --media /local/game.mkv --registry /local/grants.sqlite \
  --grant-id GAME_GRANT --out /local/drafts --chunk-frames 20000
```

This outputs `manifest.json` plus sequential `chunk-0000.json`, etc. Each
chunk contains a **draft**, not verified annotations. Review context, PTS and
continuity and record the human reviewer for every indexed timestamp; set
`timestamp_review_complete:true` on each reviewed copy. Use the existing
[temporal review planner](../temporal-review-brackets/README.md) separately
on each reviewed copy and its reviewed-readings receipt, e.g.:

```sh
python ../temporal-review-brackets/review_brackets.py \
  /local/reviewed-0000.json /local/readings-0000.json > /local/queue-0000.json
python ../temporal-review-brackets/review_brackets.py \
  /local/reviewed-0002.json /local/readings-0002.json > /local/queue-0002.json
```

Submit **multiple** chunk queues in one batch, rather than opening a video
decoder separately for each:

```sh
python frame_shards.py batch-export \
  --media /local/game.mkv --registry /local/grants.sqlite --grant-id GAME_GRANT \
  --manifest /local/drafts/manifest.json \
  --pair /local/reviewed-0000.json /local/queue-0000.json \
  --pair /local/reviewed-0002.json /local/queue-0002.json \
  --out /local/private-review
```

Draft indices contain prospective frame paths only; full rasters are not
archived until requested. Preserve global frame IDs, exact source hash,
integer PTS and reduced time base. Shard ordinals denote positions in the
returned decoder stream, **not** game rounds or scene boundaries. Separate
indices deliberately cannot infer a change window spanning a shard boundary.
No false continuity or hidden event label is created by chunking. For
boundary-adjacent analysis, use explicit separately reviewed evidence; this
tool does not synthesize overlapping or linked context.

## Exactness and limits

- Reuses the immutable native frame bridge's implementation, including its
  sealed local temporary byte snapshot and canonical PPM format, full
  decoder iteration and strict monotonic returned presentation times.
  No new frame extraction implementation or approximate timestamp seek.
- The master indexes each contiguous ordinal span, draft file SHA and
  streaming canonical locator SHA. Every reviewed index must retain the
  exact original locators and match its selected shard, and every queue must
  bind to the exact reviewed index bytes. Caller review remains evidence,
  not automatic truth, and this is not suitable for a blind benchmark.
- The batch reads draft shards one at a time, validates **all** original
  draft rows against the redecoded native occurrence even for unselected
  shards, and writes only requested rasters. Rehashing a wrong draft row
  and master cannot pass because exact original video bytes are decoded.
  Unknown, duplicate, or altered requests fail without a completed receipt.
  Multiple requested chunks share one sequential replay. Output is ordered
  by actual decoder presentation, not the ordering of command-line pairs.
- Maximum 20,000 frames per shard, 1,200,000 total returned frames, 2,000
  shards, 64 selected shard queues, 10,000 requested rasters and 8 GiB of
  exported PPM bytes. Existing 20 GiB source and 64 MiB **per JSON document**
  limits remain, as do inherited dimension and decoder constraints. Each
  bound is fail-closed, with no silent truncation.
- Master and receipt are installed last in new private directories; an
  interrupted final filesystem installation without its manifest/receipt
  is incomplete. Existing paths are not overwritten. A private source
  snapshot requires temporary extra disk space; normal cleanup removes it.
  Rechecking the active original grant before publication is mandatory.
- Global coverage is the complete **returned decoder stream** only; this
  does not prove packet completeness, recover missing timestamps or bridge
  unknown context. Two full sequential source decodes (draft then batch)
  are still necessary. We make no real-video speed, disk savings, detector
  accuracy or actual benchmark qualification claim.

## Verification

`python -m unittest -q` executes seven generated tests, using an original
silent nonzero-start FFV1 VFR fixture split into three shards. Two
out-of-order selected chunk queues produce exactly two lossless requested
native RGB rasters in presentation order; all nine source outputs are
validated, including the unselected middle shard. Independent FFprobe and
FFmpeg corroborate the integer PTS, rational time bases and exact raster
bytes. Tests also reject tamper of an unselected draft (including its
rehashed master), noncontiguous shard spans, altered/re-pinned review
locators, duplicate chunks, unreviewed indices, source tamper, limits and
fixture opt-in failures. This is source-only software plumbing; no actual
gameplay, data labels, model weights or source media ship.

The immutable bridge dependency at
`tft-vnext-train/temporal-native-frame-bridge/native_frame_bridge.py` is
pinned at SHA-256
`3a30c1bd9b80ed06b43f23b8d43828d8796a2e68ebd48fd0320768fe8ce595a8`,
verified against its GitHub source blob.
