# Offline source-bound panel replay and query

This is a reusable retrospective bridge to the existing conservative panel-body tracker. It consumes explicitly supplied original local frame rasters, an original user-provided video or reviewed frame-sequence file, exact SHA-256 references, a reviewed explicit PTS/time-base index, exact source-local geometry output, and independently reviewed literal selection/context/interval metadata. It does not extract or invent timestamps from screenshots. Hash-bound caller review is not independent verification of actual video PTS, camera ownership, selection or patch. Without a reviewed timestamp row, fields are null and no across-frame track is created.

## Input contract

Top-level manifest schema is offline-panel-replay.schema.json. All local files are relative to the authorized base directory; resolved paths outside base are rejected. Every file SHA is checked. Replays accept user_provided_video or user_provided_frame_sequence asset kind with reviewed_explicit_pts index, or generated_fixture_sequence with generated_fixture_pts for generated tests. An explicit frame order is used; never sort a guessed timeline or interpolate.

Manifest:
- schema_version: tftleopard-offline-panel-replay/1.0
- asset: file, sha256, kind
- locale: exact declared catalog locale (e.g. en_US); ambiguous printed names abstain
- timestamp_index optional file+sha256
- frames: each raster file+sha256, native_size [width,height], review file+sha256 and geometry file+sha256

Timestamp-index JSON: asset_sha256 equal original asset, basis as above, rows of source_sha256, integer pts, positive integer time_base pair, reviewed:true and reviewer_id. No implicit creation from stage, source filename, date or frame number. A source hash can bind only one index row; repeated frame content is not a new timestamped occurrence.

Geometry JSON: exact source-bound existing Sol board mapping document (source_sha256, frame_size, context and positions). Reviewed source geometry/contact only can support conservative same-hex tracking; raw detector/bottom center remains a candidate. The replay does not calibrate a board from pixels.

Review JSON:
- source_sha256 and frame_size equal exact raster.
- context: same source_sha256, reviewed flag/reviewer_id, explicitly observed own-view/phase/owner context key/camera/segment/stage and optional patch_evidence file+sha256. Patch evidence itself is source-bound JSON with patch and independently reviewed flag/reviewer_id. Absent/unreviewed patch cannot establish a patch-verified canonical direct observation.
- interval: exact current source_sha256, previous_source_sha256, reviewed flag/reviewer_id, clear_continuity, camera_cut, roster_change, explicitly reviewed between observed samples. Initial direct anchor can seed with initial context review, never a claimed prior interval.
- body_reviews map by existing geometry observation ID: same source SHA, independently reviewed flag/reviewer_id, explicit visible boolean, owner context key, exact geometry bbox raw-RGB crop_sha256. Replay freshly computes a lightweight deterministic color/edge crop appearance feature; no caller-supplied confidence.
- selection_reviews: same source SHA, independently reviewed flag/reviewer_id, body_id, literal printed_name, printed_name_verified and association_verified flags, exact association_kind (unambiguous_visible_selection or verified_continuous_click_selection only), name_bbox/name_roi_sha256 and association_bbox/association_roi_sha256. Literal raw display is preserved without body ID when association not directly reviewed.

Example structure is intentionally described rather than bundling private source rows; test_offline_panel_replay.py builds complete generated fixture documents from prior generated tracker cases. SHA values are lowercase SHA-256 of exact bytes; ROI hashes are raw RGB bytes of native half-open crop, not encoded file.

## Run

    python offline_panel_replay.py replay --manifest /authorized/replay/manifest.json --base /authorized/replay --out /authorized/replay/private-replay.json

    python offline_panel_replay.py query --replay /authorized/replay/private-replay.json --source-sha256 EXACT_SOURCE_SHA

    python offline_panel_replay.py query --replay /authorized/replay/private-replay.json --track-id TRACK_ID

Replay output contains explicit verified-by-review PTS/time-base or null, source and evidence hashes, raw literal observations and per-body candidates. Direct source-visible observation may carry a canonical reference observation only under the original strict reviewed selection/patch/own-board geometry rules; propagated tracks always canonical_id null and remain unconfirmed hypotheses, with original time-gap, age, conflict, cut, roster, owner, movement/hex and appearance reset/abstention rules. Query returns only recorded samples, no interpolation; accidental changed row checksum rejected (not a signature/authentication). Store actual replay output locally, not public.

22 generated tests passed (9 exact fixture replay/query tests +13 previous generated track-contract tests), including source/asset/crop/index mismatch, explicit vs unknown timestamps, reviewed interval mismatch, cut/roster/scout/combat resets, noncanonical propagation, generated-vs-user timing basis, source query and tampered query checksum. Old generated controls reused, new fixture pixels original synthetic only. No actual time-addressable genuine source adjacent-frame pair available; real trajectory accuracy and temporal precision remain unknown. This is a reusable data-evidence contract and replay tool, not an automatic tracker performance claim.
