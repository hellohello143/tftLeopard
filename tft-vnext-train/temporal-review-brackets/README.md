# Which frame should I review next?

This offline development tool proposes real, indexed frames for a human to inspect when **two reviewed HUD readings disagree**. It never places an exact game event on a timeline. Sparse observations may enclose multiple changes, including reversals. If both endpoints agree the tool emits no interval; it does not assert the state stayed constant.

Suppose reviewed gold is 24 at 0 ms and 26 at 100 ms. Available frames are at 0, 10, 17, 30, **55**, 100 ms. It requests the 55 ms frame, not the middle frame by ordinal. If that review is readable, neither resulting subwindow is wider than 55 ms. A third value can leave *two* contrasting subwindows. An unreadable frame breaks the chain rather than pretending the time was narrowed. Even two adjacent decoded frames with different readings only bound the change to **(left PTS, right PTS]** on the presentation clock; they do not reveal the action, event count or simulation tick.

## Run

Python 3, standard library; offline; no model, database, network, or codec required by the planner. The optional integration test uses installed FFmpeg and FFprobe.

```sh
python review_brackets.py index.json reviewed-readings.json --budget 16 > review-queue.json
python review_brackets.py index.json reviewed-readings.json --budget 16 --audit > restricted-windows.json
python -m unittest -v test_review_brackets
```

After reviewing any requested frames, append independently read values (or explicit hidden/ambiguous statuses) to the local readings document, repin it in your own workflow and rerun. No data are written by the program except JSON to standard output. The caller controls access to input/output files.

## Inputs and boundaries

- Use the timestamp index from [the timed inference scheduler](../current-set19-identity/timed_inference_scheduler.py): schema `tftleopard-timed-inference-scheduler/1.0`, exact asset SHA-256, timestamp basis, and strictly increasing rational PTS rows. Each row binds a unique frame ID to its encoded raster digest and native dimensions. This planner only reads metadata; **run the scheduler's pixel verification or independently verify source frames before review**. It does not open the original media or assert the source is authorized.
- The separately reviewed receipt binds exact index bytes, exact source asset digest, single game and own POV. This is a caller attestation, not independently verified authorization or adjudication. Use only locally permitted, development material; never give it a locked benchmark or use its targeted samples as an unbiased accuracy estimate. A generated index uses `generated_fixture_pts` and purpose `generated_fixture`; an authorized development index uses `reviewed_explicit_pts` and purpose `authorized_development`. An untimed still or Match-V1 wall-clock timestamp is not admissible.
- Adjacent frames must have the same reviewed own-view segment/camera/view/phase and dimensions, a reviewed clear interval explicitly binding the preceding frame ID and digest, no cut and a gap no larger than 300 ms (configurable up to 1,000 ms). There is no cross-source, cross-scout-view, cross-gap or cross-cut interpolation. Missing/unknown context is not own view. Only the observed row order, not a nominal FPS, determines eligible frame times.
- Each reading is manually reviewed, explicitly visible/hidden/ambiguous and bound to its exact frame digest. Fields: `phase.round_raw`, `lobby.level`, `economy.gold`. Hidden/ambiguous values are null and break that field's chain. Never feed machine predictions as human readings. A visible value of zero gold is not null. A generated fixture may simulate the review signal for testing; it must never be reclassified as gameplay evidence.

Minimal receipt shape (replace placeholders with reviewed evidence; SHA-256 values are 64 lowercase hex characters):

```json
{
  "schema_version": "tftleopard-temporal-review-brackets/1",
  "asset_sha256": "<source asset digest>",
  "index_sha256": "<digest of timestamp index bytes>",
  "purpose": "authorized_development",
  "single_game_single_own_pov_reviewed": true,
  "reviewer_id": "local-reviewer",
  "game_id": "game-key",
  "own_pov_id": "pov-key",
  "development_only_not_held_out": true,
  "local_review_permitted": true,
  "readings": [
    {
      "frame_id": "f0",
      "source_sha256": "<encoded raster digest from index>",
      "field": "economy.gold", "value": 24, "status": "visible",
      "reviewed_by_human": true, "reviewer_id": "local-reviewer"
    }
  ]
}
```

## Outputs, limits, verification

The queue uses the actual available timestamp nearest each contrasting pair's temporal midpoint (earlier frame wins a tie). This minimizes the maximum of the two resulting interval widths **conditional on readable review**. Requests for the same frame combine fields. A finite budget ranks by summed conditional width reduction, then field count, then earlier time. This is not a globally optimal multi-round search or an estimate of how often the model is right. An unproposed window remains in the restricted audit even when no candidate fits or the budget is exhausted.

The queue contains only source-bound frame locators, field names and receipt metadata, not endpoint readings. It is **not blind evaluation**: selection itself depends on disagreed values. The separate restricted audit contains both values, both locators and widths in exact rational seconds. Outputs are for the annotator only; do not inject future endpoints or the selection signal into an online policy or any causal feature stream.

16 generated tests passed, including exhaustive discrete minimax checks on 126 small timestamp grids and an end-to-end variable-frame-rate test. The latter generated a silent FFV1 clip, probed its container PTS/time base, decoded its native RGB frames, bound lossless PPM frame hashes, and ran both CLI modes. This verifies software plumbing, not actual annotation savings, action localization, detection accuracy, rights, or benchmark qualification. No real gameplay, human study, raw media, private labels or model weights ship here.
