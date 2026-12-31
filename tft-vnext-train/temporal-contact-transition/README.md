# Two exact source-time contact endpoints: possible positional change only

The existing HUD temporal review brackets compare scalar fields; the sparse track audit checks association quality, and the panel identity tracker deliberately refuses to propagate across changed hexes. The reviewed contact adapter yields one candidate screen slot from two independent visible stationary contact reviews but does not have native time. This small offline bridge compares **two** such exact endpoint observations under independent anonymous-instance and unchanged camera/view interval reviews.

It is not object tracking, movement tracking, gameplay event extraction, an owner/deployment inference, an empty-cell label, or a training benchmark. Different endpoint slots only support a **possible positional change hypothesis** at sampled display occurrences, even when reviewers independently saw the same anonymous instance. Same endpoint slot only describes repeated sampled screen-cell observations, not stationary continuity. No precise event time, interpolation, inferred move/action, trajectory, game clock, continuous presence, body identity, or event count is produced.

## Exact local inputs

Use the original completed native single or batched shard frame export receipt (pinned before the contact comparison), current local-analysis grant and actual PPM bytes. The adapter reuses the [native PPM/body-intake validator](../temporal-body-intake/README.md). Native frame IDs must be consecutive in the returned dense decoder stream, PTS/time-base must be exactly those in the original receipt, strictly increasing and no farther apart than the explicit bound (1–300 ms). The decoder stream is not an inferred game clock; completeness is only what the existing native export validates. Identical native raster hashes at two different presentation occurrences do not count as distinct contact evidence.

Create two RGB PNG endpoint files from those native exact PPM pixel bytes (the [native-to-body intake bridge](../temporal-body-intake/README.md) already provides this encoding). For each endpoint a local pinned JSON config refers to actual existing source image, original source-specific reviewed calibration profile, and two independent contact review documents accepted by [contact-evidence-adapter](../board-coordinate-map/contact-evidence-adapter/README.md) (with a distinct adjudicator). The adapter verifies every listed artifact hash, decodes PNG and compares native RGB bytes to the exact original PPM, reruns the contact review gate, and does not accept a previously edited mapping result as truth. No mask is needed in this narrow bridge: visible mask, proxy, unknown, occluded or ambiguous contact cannot provide a candidate.

Endpoint JSON `tftleopard-timed-contact-endpoint/1`:
```json
{
  "schema":"tftleopard-timed-contact-endpoint/1",
  "locator":{"frame_id":"f00000000","source_sha256":"PPM_ENCODED_SHA","file":"frames/f00000000.ppm","pts":17,"time_base":[1,1000],"frame_size":[1280,720]},
  "png_file":"private-frame.png","png_sha256":"EXACT_PNG_SHA",
  "profile_file":"profile.json","profile_sha256":"EXACT_REVIEWED_PROFILE_SHA",
  "first_review_file":"contact-review-a.json","first_review_sha256":"EXACT_CONTACT_REVIEW_A_SHA",
  "second_review_file":"contact-review-b.json","second_review_sha256":"EXACT_CONTACT_REVIEW_B_SHA",
  "adjudicator":"endpoint-review-adjudicator"
}
```
Illustrative fabricated values only. The listed private relative paths must be within `--private-root`; source PPM stays in its original export tree.

Two **separate** independently conducted interval/link reviews reference the exact two endpoint receipt byte hashes in chronological order, their original full native locators and each source-local contact observation ID. The review must establish visually traceable **anonymous same instance** from endpoint to endpoint without relying on character name, same cell, similar appearance, tracker ID, or proximity. This is not an automated cross-cell tracker: the existing same-hex track hypothesis is never used as proof of a movement link. A distinct third adjudicator attests the independent interval comparison. Link review document:
```json
{
  "schema":"tftleopard-anonymous-contact-link-review/1",
  "scope":"independent_anonymous_instance_and_context_interval_review",
  "export_receipt_sha256":"ORIGINAL_NATIVE_EXPORT_SHA",
  "endpoint_sha256":["LEFT_ENDPOINT_CONFIG_SHA","RIGHT_ENDPOINT_CONFIG_SHA"],
  "endpoint_locators":[{"frame_id":"f00000000"},{"frame_id":"f00000001"}],
  "endpoint_observation_ids":["left-observation","right-observation"],
  "reviewer_id":"interval-reviewer",
  "independence_attested":true,
  "segment_id":"reviewed-segment",
  "camera_id":"reviewed-fixed-camera",
  "own_view_session_id":"reviewed-own-view",
  "stage":"reviewed-stage",
  "phase_view":"own_planning",
  "interval_state":"clear_same_camera",
  "association_state":"same_anonymous_instance",
  "evidence_sha256":"ACTUAL_PRIVATE_INDEPENDENT_INTERVAL_REVIEW_RECORD_SHA"
}
```
Replace abbreviated example locators with exact **full** native locator objects (including source hash, PTS, time base, file and dimensions). Context values are opaque actual reviewed keys; null for unknown, never guessed placeholders. View state is own_planning, scout, camera_changed, combat or unknown. Interval state is clear_same_camera, cut, unknown, occluded or view_changed. Association state is same_anonymous_instance, possible_same, different or unknown. Only both fully affirmative independent same-instance/unchanged-own-view reviews support endpoint comparison; unknown, possible link or disagreement is withheld. The hashes pin the actual configuration and original source/ROI evidence, but reviewer independence, actual interval/name-free association truth and record-level evidence references remain caller-attested; the tool does not reconstruct human observation or trust a machine tracker.

## Run

Python 3.12, NumPy, Pillow and existing verified frame export/acquisition dependencies. From this directory:

```sh
python -m unittest -v test_contact_transition.py
python contact_transition.py --receipt PRIVATE_EXPORT/receipt.json --receipt-sha EXACT_EXPORT_SHA \
  --registry PRIVATE_GRANTS.sqlite --grant-id ACTIVE_GRANT --private-root PRIVATE_ENDPOINT_ARTIFACTS \
  --left private/left.json --left-sha EXACT_LEFT_SHA --right private/right.json --right-sha EXACT_RIGHT_SHA \
  --first-link private/link1.json --first-link-sha EXACT_LINK1_SHA \
  --second-link private/link2.json --second-link-sha EXACT_LINK2_SHA \
  --adjudicator THIRD_LINK_REVIEWER --max-gap-ms 300 > private/transition-candidate.json
```
Generated fixtures require explicit `--include-fixtures`. The original active local analysis grant is checked before/after; no training/evaluation/publication or new rights granted. Private input/log output only.

## Candidate-only result and failure fence

Both endpoints must independently produce a single supported contact adapter screen-slot candidate in reviewed own planning view (stationary, actual visible floor contact, conservative combined review uncertainty). Both source-specific reviewed profiles must have identical explicit screen-coordinate calibration geometry (same viewport, board/grid anchors/parity, bench polygons and alignment), not merely similar arena layout. This deliberately withholds where independent profile reviews differ; it does not register or infer a camera transformation. Cuts, scout/combat or other view, camera disagreement, nonadjacent decoded occurrences, gap above bound, repeated native pixels, occlusions, ambiguous cell boundary, unknown or disagreeing anonymous link and unverified positional endpoints all withhold the comparison. Individual endpoint contacts remain separately local candidate observations; no two-point inference fills missing contacts.
 
If both endpoint candidates and anonymous association pass all gates:
- equal screen slot: `observed_same_endpoint_slot:true` and `possible_slot_change:false`, **only for these two sampled occurrences**;
- different slot: `possible_slot_change:true`, `observed_same_endpoint_slot:false`, a candidate comparison only. No statement about how, exactly when, why, number of actions, transfer, path, deployment or ownership.
- withheld: both flags null, reason explicit.

Output preserves exact source-local endpoint locators and rational presentation gap, not inferred precise event timing. No event/action/store records or training labels. Candidate coordinates and source-local IDs are private.

## Verification

Nine generated integration tests use a genuine original silent FFV1 RGB video composed of illustrated moving/unchanged contacts; actual native frame index and exact reviewed requests, PPM export under generated active grant, lossless native PNG bytes, actual existing projective board mapper via contact adapter and independent synthetic review artifacts. Verified changed and repeated endpoint slots, exact 100ms PTS, repeated native pixels despite distinct occurrences, nonadjacent frames, short gap bound, cut/occlusion/scout/camera and ambiguous anonymous link, unknown contact state and a true ambiguous hex boundary, changed calibration, altered native locator/PNG substitution, link review alias and scope rejection. All reviews are synthetic contract illustrations. No actual gameplay, new training footage, movement ground truth or model gains measured.

Pinned dependencies: `../temporal-body-intake/body_intake_bridge.py` SHA-256 `639a3f7f610be9bb2059c2d09e85c0ec3ba60bf3cd87e30a5ba87fa782d85395`; `../board-coordinate-map/contact-evidence-adapter/contact_evidence.py` SHA-256 `3c9c96ed9e3461e08d4c3e4457207084c136c9fa239814bae1aefcc0e715f005` (these also validate established lower-level dependencies).
