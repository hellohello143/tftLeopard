# Offline time-indexed inference scheduler

A lean decision API for explicit, authorized local frame sequences. It does not decode video or establish whether PTS/scene review assertions are actually correct; caller supplies a timestamp index against an exact local asset and individually hashed raster files. No web acquisition, guessed PTS for thumbnails, interpolation, identity, owner or model assignment. The scheduler produces only `run_inference`, `skip_exact_repeat`, or opt-in `defer_similar_frame`. Every frame carries exact source bytes SHA, native RGB SHA, native size, source asset SHA, timestamp index SHA, policy SHA, explicit original PTS/time base, and current observation status `not_produced_by_scheduler`. Artifact reference is restricted to exact repeated decoded RGB raster, with its **original** source evidence and timestamp separate; there is no observation transfer or assignment on the current time row.

## Contract

- `TimedInferenceScheduler(base, asset, index, policy=Policy())` consumes local relative file references `{file,sha256}` under `base`. `asset.kind` must be `user_provided_video`, `user_provided_frame_sequence` or `generated_fixture_sequence`. Asset and timestamp index bytes are checked. Unknown/non-increasing timestamps or out-of-order frame calls reject; repeated source bytes at different indexed times are legitimate.
- Index document `schema_version: "tftleopard-timed-inference-scheduler/1.0"`, `asset_sha256`, `basis: "reviewed_explicit_pts"` (local supplied sequence) or `"generated_fixture_pts"`, `rows` array. Each row: unique `frame_id`, native raster `file`, `source_sha256`, `frame_size` (`[width,height]`), explicit integer `pts`, positive integer pair `time_base`, `timestamp_reviewed:true`, `timestamp_reviewer_id`; optional `context` with reviewed flag, reviewer identifier, `segment_id`, `camera_id`, `view`, `phase`. Optional `interval` must contain `previous_frame_id`, `previous_source_sha256`, reviewed/reviewer, `state:"clear"`, `camera_cut:false` before continuity is eligible. Unknown context, omitted interval, cut, changed scene/dimensions, or adjacent gap >300 ms force a fresh decision and reset; default refresh every 1000 ms even on identical bytes. Caller attests context, not a machine fact.
- Optional source-bound `critical_rois` = list of `{roi_id,bbox_xyxy_px,rgb_sha256}` (half-open native coordinates, raw RGB crop digest). Exact pixel verification runs every frame, including repeats. For *similarity* deferral both current and inference-anchor row must explicitly set `critical_roi_layout_reviewed:true`, nonempty same ROI layout, all ROI raw pixel checksums equal. Remaining full native pixels are compared against the **last successfully confirmed inference**, not the previous frame, so gradual drift accumulates. Default disables similarity deferral; opt-in uses fixed heuristic full-raster mean absolute channel change, changed pixel fraction and maximum tile mean. Any changed critical pixel forces inference. A similar frame is neither exact nor an observation; no anchor artifact is referenced. This is not an evaluated event-recall guarantee, and caller-defined critical coverage may miss relevant small changes.
- `step(frame_id)` is sequential; only `confirm_inference(frame_id, artifact)` after successful local inference establishes an anchor, where artifact bytes are hash-checked and JSON contains matching `frame_id`, `source_sha256`, `raster_rgb_sha256`, `timestamp_index_sha256`, `inference_completed:true`. It does not assert quality of the inference payload. A failed/omitted completion leaves no eligible anchor; `fail_inference(frame_id)` clears it. Artifact references retain original source and PTS, never rebind results to a different raster/time.
- Exact encoded repeats are rehashed and may reuse only the same previously decoded RGB array (no previous output state). Distinct encoded bytes decode independently, even if decoded RGB parity permits exact-repeat scheduling. Every ROI digest is independently recomputed. Context/cut/periodic gates apply equally to both.

```python
from timed_inference_scheduler import TimedInferenceScheduler, Policy
scheduler = TimedInferenceScheduler(local_root, asset_ref, index_ref, Policy())
for frame_id in ordered_ids:
    decision = scheduler.step(frame_id)
    if decision['decision'] == 'run_inference':
        # Use your existing offline pixel inference, then write the matching
        # result-artifact JSON and pass its relative path and SHA-256.
        scheduler.confirm_inference(frame_id, result_artifact_ref)
    # Maintain explicit unknown for skipped/deferred current observations.
```

## Validation (generated only)

Ten generated regression tests passed: same encoded bytes and equal decoded RGB with differing encoding, forced refresh/gap, cut/scene/unknown context, bounded change relative to confirmed anchor and critical pixel override, default nonidentical inference, unreviewed critical coverage, native visual/ROI layout change, failed/unconfirmed inference, exact order/hash mutation, duplicate PTS, critical ROI hash mismatch. 30-original-procedural-frame native1280 sequence exercises decision logic; no game pixels and no model actually run (artifact stub confirmations only).

| Path | Run-inference decisions | Exact-repeat skips | Similar deferrals | Scheduler p50 / p95 |
|---|---:|---:|---:|---:|
| Default exact-only | 10 | 20 | 0 | 0.41 / 24.58ms |
| Explicit opt-in similar | 8 | 20 | 2 | 0.39 / 65.99ms |

These are constructed repetitive inputs, not real-world compute savings or recall. Warm timing includes local source file rehash, RGB decode if needed, exact ROI hash checks and optional comparison. Opt-in similarity added costly native comparison on rare changed frames; default exact-only is recommended until real authorized consecutive footage can validate the precision/recall tradeoff. Generated artifact confirmations do not test an actual engine. **Real timed source frames: 0. Actual vision inference runs in fixture: 0.** No gameplay temporal accuracy, inferred trajectory or capture patch.
