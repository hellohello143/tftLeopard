# Visible contact is not the bottom of a foreground mask

The existing exact-source [board-coordinate mapper](../README.md) correctly distinguishes reviewed contacts from bbox-bottom and machine foot proxies; its positional export accepts separate one-reviewer contact/ROI evidence. This additive, stricter diagnostic adapter handles one source-local contact under **two independent visible-contact reviews**, optional exact foreground-mask evidence and conservative uncertainty. It wraps (does not modify) the existing reviewed geometry mapper, and returns a **candidate screen-coordinate slot only**, never its reviewed-owner deployment or occupied/empty claim. It does not feed its output into the authoritative occupancy exporter. No body count, unit identity, ownership, motion timeline, training or real accuracy is inferred.

## Inputs

Local authorized retrospective postgame still or original generated software raster only. Native unrotated PNG/JPEG; no rescaling, interpolation or transformed screenshots. Pin exact encoded source SHA-256 and the existing manually reviewed same-source calibration profile SHA-256. The adapter verifies byte digests, decoded RGB digests, dimensions and exact ROI crop bytes. Keep profile and review documents private. Never use a transferred arena profile or guessed orientation as reviewed geometry.

Two separate humans, working blind to the other's judgment, review **the same isolated, source-local observation and same exact subject ROI**. A different adjudicator explicitly authorizes the comparison. Neither body class nor ownership is assumed; subject can remain otherwise unidentified. Review schema (invented illustrative fields):
```json
{
  "schema":"tftleopard-independent-contact-review/1",
  "scope":"independent_local_visual_contact_review",
  "source_sha256":"EXACT_ENCODED_SOURCE_SHA",
  "native_rgb_sha256":"EXACT_NATIVE_RGB_SHA",
  "frame_size":[1280,720],
  "observation_id":"source-local-contact",
  "reviewer_id":"first-reviewer",
  "roi_xyxy_px":[210,300,280,390],
  "roi_rgb_sha256":"EXACT_NATIVE_RGB_CROP_SHA",
  "state":"visible_floor_contact",
  "motion":"stationary",
  "point_xy_px":[240,360],
  "uncertainty_px":2,
  "bbox_xyxy_px":null,
  "direct_visible_floor_contact_verified":true,
  "independent_from_other_review":true
}
```

- `visible_floor_contact`: only when the actual visible physical contact between the reviewed subject and floor is directly apparent, not apparent visual center, glow, shadow, VFX, cape/tail bottom, collision origin, silhouette edge, guessed foot or hex center. Explicit uncertainty radius in native source pixels must be positive and its entire disk inside the review ROI. `motion` must independently be `stationary` for this candidate occupancy check; do not infer stationary from a single pixel pattern. Where one still cannot establish it, use `unknown` and withhold.
- `visible_mask_only`, `inferred`, `occluded`, `ambiguous`, `unavailable`: explicit unknown contact point and uncertainty (null), direct verification false. If a mask is visible but the actual floor contact is hidden, the review must not mark visible contact.
- `bbox_bottom_proxy`: supply only a native half-open box inside ROI, null observed point and uncertainty, direct verification false. The adapter records the proxy midpoint/bottom convention separately, never maps it to a slot.
- Motion vocabulary: stationary/moving/dragged/airborne/unknown. Independently reviewed nonstationary or unknown withholds. Boxes are optional source-local geometry and do not establish a body or floor point.

Only optional *visible foreground* mask evidence is supported: a binary grayscale PNG (literal L-mode 0/255 pixels, exactly native ROI-sized, no alpha/transforms/rotation/probability map). 255 may represent manually marked visible foreground or machine candidate foreground, not necessarily a full body. Pair it with a separate pinned descriptor. The binary segmentation might include a tail/weapon, or omit an occluded foot; it is never treated as contact support. Descriptor (invented illustration):
```json
{
  "schema":"tftleopard-visible-foreground-mask/1",
  "scope":"manual_visible_foreground_only",
  "source_sha256":"SOURCE_SHA",
  "native_rgb_sha256":"RGB_SHA",
  "observation_id":"source-local-contact",
  "roi_xyxy_px":[210,300,280,390],
  "roi_rgb_sha256":"CROP_SHA",
  "mask_sha256":"EXACT_MASK_PNG_SHA",
  "method_evidence_sha256":"EXACT_PRIVATE_MASK_REVIEW_RECORD_SHA",
  "reviewer_id":"mask-reviewer"
}
```
For machine mask proposal scope use `machine_foreground_proposal_only`, reviewer null, actual frozen method evidence digest. A mask from a different scale, source, observation or ROI cannot be reused. The adapter verifies exact local PNG bytes and native mask alignment and reports foreground pixel count only. It does not validate segmentation truth, infer a contact from contour shape, generate GrabCut masks (not warranted without real source/contact truth), or promote machine proposals. Independence, human observations, actual mask meaning and rights remain caller-attested; hashes are integrity commitments, not proof of source authorization or review truth.

## Run

Python 3.12, Pillow, NumPy (existing mapper). From this directory:

```sh
python -m unittest -v test_contact_evidence.py
python contact_evidence.py --source private/still.png --source-sha EXACT_SOURCE_SHA \
  --profile private/reviewed_profile.json --profile-sha EXACT_PROFILE_SHA \
  --left private/reviewer_one.json --left-sha EXACT_REVIEW_ONE_SHA \
  --right private/reviewer_two.json --right-sha EXACT_REVIEW_TWO_SHA \
  --adjudicator THIRD_REVIEWER --scope authorized_local_postgame_diagnostic \
  --rights-evidence-sha EXACT_PRIVATE_RIGHTS_RECORD_SHA \
  --mask private/visible_mask.png --mask-descriptor private/mask_review.json \
  --mask-descriptor-sha EXACT_MASK_DESCRIPTOR_SHA > private/contact_diagnostic.json
```
Omit all three mask arguments when no mask is available. Use `generated_software_fixture` scope for original generated material only. Actual authorization evidence, native reviewed calibration and scene remain independently required. Inputs are local and exact hashes are mandatory. No network or live game. The output is a private source-local diagnostic, not a reviewed-contacts or occupancy-store import format.

## Candidate gate

If either reviewer cannot directly establish visible floor contact, abstain (including disagreement). Both must establish stationary, and the exact profile must have supported own/scouted planning context. Their position uncertainty disks must overlap; disjoint disks disagree and abstain. Never average two reviewed points to invent a measurement. Select the original left point and use radius `max(left radius, distance(left,right)+right radius)`, enclosing both reviewer disks. If this conservative disk crosses the review ROI, abstain. Pass only that explicitly reviewed point to the existing mapper, with region unspecified so it evaluates support against board and bench geometry, and actor kind/owner unknown. Require accepted exact-source board calibration, a unique supported cell from the existing uncertainty-aware mapper and no transferred profile. Ambiguous slot intersections/calibration failures abstain; the adapter does not pick nearest slot when several are plausible. Bench candidates require reviewed polygons and accepted board calibration in this deliberately narrow version.

Even success only returns `candidate_screen_slot` and `status: candidate_only`; `occupancy`, `deployment_rc`, owner bench slot, empty, match and time remain null. It never marks a slot occupied, assigns a champion, confirms a body or infers empty tiles. One contact pair per call; candidate collisions across separately reviewed observations remain unresolved and must not be merged into confirmed occupancy. The output may contain source-local coordinates and IDs; retain privately.

## Evidence

10 original generated tests passed using layered illustrated geometry with a tail extending below floor contact, a separately generated ROI foreground mask, overlaid occluder and adjusted visible mask; valid direct two-reviewer contact produces one screen candidate identical with or without a mask; mask-only/hidden/proxy/inferred/ambiguous, drag/airborne/movement/unknown, disagreement, joint ROI boundary, ambiguous hex boundary and invalid calibration abstain. Bench candidate is screen-only. Tested native source, profile, ROI, mask digest tampering, binary mask validation, reviewer alias and machine-mask nonauthority. Actual existing mapper used against generated projective geometry. No actual gameplay image, automatic contact detector, production changes, accuracy or runtime gain.

Pinned original mapper SHA-256 `9dc879d8680182d39cad1fb705fa1946983675597e7fe0338a5bf72e9c910732` for `../board_coordinates.py`. Source-only manifest; no images, masks, private contact or review rows.
