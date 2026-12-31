# Audit sparse body-association links, not global identities

The current [PanelBodyTracker](../current-set19-identity/panel_body_track.py) already rejects unverified contexts, ambiguous same-hex associations, missing bodies, view/camera/roster changes and excessive time gaps. Its propagated IDs are hypotheses only. [ByteTrack](https://arxiv.org/abs/2110.06864) suggests recovering weak detections by association, but weakening this tracker's gates before independent tracking annotations exist would give a false sense of continuity. This new component instead makes such a prospective change **measurable** while retaining the conservative existing default.

Run a frozen tracker offline on an explicit completed-game local sample sequence. Keep its trace separate from an independent reviewer’s observed instance correspondences. The auditor counts supported/wrong adjacent links, lost link opportunities, ambiguous gold, and prohibited reuse. It does not generate tracks, labels, canonical IDs, interpolated positions, gameplay events or timestamps.

## Run locally

Python 3.12, the existing frame export/body intake/acquisition modules, and their installed dependencies. From this directory:

```sh
python -m unittest -v test_track_audit.py
python track_audit.py --receipt PRIVATE_EXPORT/receipt.json \
  --expected-receipt-sha PINNED_EXPORT_SHA256 \
  --registry PRIVATE_GRANTS.sqlite --grant-id ACTIVE_GRANT \
  --trace-file PRIVATE_FROZEN_TRACE.json --gold-file PRIVATE_BLIND_REVIEW.json \
  --max-gap-ms 300 > PRIVATE_AGGREGATE.json
```

Real material requires both active local analysis and explicit evaluation scope. Generated fixtures require `--include-fixtures` and remain synthetic. A private original native single or sharded frame export, pre-established exact receipt digest, and complete exported occurrence list are mandatory. The adapter reuses the body bridge's pinned receipt validator and native PPM hash/header/size checks, and rechecks the current grant after reading. It does not authenticate an arbitrary receipt, re-decode the original video, confer rights, or convert stills to a sequence. Audit keeps exact PTS and rational time base (no rounded frame clock, FPS-derived times or timestamp interpolation); a frame ID identifies an occurrence, not necessarily distinct pixels.

### Two independent local JSON records

See generated tests for working shapes. Neither file may omit a selected occurrence—even an empty detection must have an entry. They both use:

```json
{
  "schema": "VERSION",
  "source_export_sha256": "PINNED_EXPORT_SHA256",
  "scope": "SCOPE",
  "frames": [
    {"locator":{"frame_id":"f00000000","source_sha256":"HASH","file":"frames/f00000000.ppm","pts":37,"time_base":[1,30],"frame_size":[1280,720]},"rows":[]}
  ]
}
```

Example locator values are invented. Copy the exact locator fields from the actual native export receipt.

- Trace schema `tftleopard-panel-track-trace/1`, scope `frozen_panel_tracker_outputs`. Each frame contains the actual output list of `PanelBodyTracker.step`; reset tracker before this complete selected sample sequence (if comparing alternative trackers, adapt output without changing its association semantics). The track key defines the candidate association, not the character name. Unknown statuses may not have a track/identity. A hypothesis may not have a canonical ID. All source-local body IDs and their source hashes must be distinct/bound appropriately.
- Review schema `tftleopard-independent-sparse-instance-review/1`, scope `independent_blind_instance_review_shared_body_universe`. Each frame also has `context`: exact independently reviewed tokens `segment`, `owner`, `view`, `camera`, `stage`, `phase`, `patch`; use null for unverified context. `incoming` is `start` on frame 0 only; for each subsequent interval use `clear` **only when independently reviewed intervening footage proves continuity**, `cut`, `change`, or `unknown`. An interval can include unsampled decoded frames; do not guess the interval from its two endpoints. `interval_review_sha256` references the exact private reviewer evidence record. Each gold row has `body_id`, `instance_id`, `evidence_sha256` referencing private independent row evidence. Instance keys reflect visually traceable individual bodies, not character names; different copies of a character must have different keys, and inability to distinguish copies means null. Review the exact same proposed-body universe, not just successful tracks. The scope and record hashes are caller attestations, not verified human reviews or proofs of their truth; preserve private evidence records for later scrutiny. The adapter verifies exact raw frame bytes, occurrence bindings, and correspondence structure, but cannot authenticate that the human was blind to the tracker or inspect an unprovided review artifact.

### What counts

- Clean adjacency requires same verified context, own planning view, independently clear interval, changed raster, and elapsed source PTS gap <= the explicit maximum (never more than 300 ms). Cuts, unknowns, change, repeated raster and long intervals are excluded and enumerated. No link opportunity is counted across excluded boundaries; recurring track keys crossing or reappearing after incompatible/missing samples instead produce safety counters.
- A correct candidate adjacent link uses the same track key on two independently identified equal **instance** keys; a wrong link reuses the track key across different reviewed instance keys. Same-character copies do not excuse an incorrect association. Either endpoint unknown excludes the candidate from the precision denominator, but the excluded count remains visible.
- Retention is correct adjacent links divided by all adjacent opportunities with the same known instance visible on both reviewed body sets. A changed track key or missing key is not a retained link. Ordinary direct re-anchors change IDs; `same_instance_track_key_changed` is therefore a fragmentation **symptom**, not necessarily an identity error or MOT ID switch. Track precision is correct divided by correct+wrong known candidate links. Ratios with no denominator are null, never 100%.
- A track key first appearing as a hypothesis without an earlier observed anchor, reusing across a rejected boundary, or reappearing after a sample where that track is absent counts separately. Multiple track/body assignments in one sample are rejected. Adjacent link counts are sparse sample units, not seconds or independently drawn games. This is conditional on the supplied body set, so missed detections, false detections, OCR/canonical identity accuracy and global temporal metrics such as HOTA, IDF1 or MOTA require separate properly scoped evaluation. See [HOTA](https://link.springer.com/article/10.1007/s11263-020-01375-2) for the distinction between detection and association evaluation.

## Verification

Eight generated tests: actual current tracker seeded/re-anchored with generated body observations, copy switches, partial unknowns, local source locators, boundary/gap/roster/camera/repeated-pixel resets, impossible duplicate assignments, independent exhaustive two-body partial-assignment oracle, both actual generated-video native single and sharded exports including tampering and fixture-scope checks. Production tracker and default unchanged. No real game trace/instance oracle, no additional footage, no measured gameplay gain, no training. Source-only manifest excludes private files, source raster data and individual prediction/review outputs.

Runtime dependency `../temporal-body-intake/body_intake_bridge.py` SHA-256: `639a3f7f610be9bb2059c2d09e85c0ec3ba60bf3cd87e30a5ba87fa782d85395`; existing body bridge checks its own pinned dependencies. Tests reuse generated setups from `../temporal-body-intake/test_body_intake_bridge.py` and `../current-set19-identity/test_panel_body_track.py`.
