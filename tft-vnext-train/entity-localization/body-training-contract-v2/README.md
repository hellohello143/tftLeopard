# Owner-local body training data admission v2

No real imagery admitted. Actual source recording permission and applicable game/publisher/model rights for private training must be checked separately; owning a recording does not settle all underlying rights. A rights attestation is an audit pointer, not legal verification. Existing third-party preview diagnostics must not silently become training data.

## Local intake
Explicitly select original local stills from one match/recording, preserve native raster and record opaque group IDs:

    python intake.py private-images intake-game-01.json game01/frame001.png game01/frame013.png --creator owner-a --recording rec-01 --match match-01 --duplicate-family family-01 --partition train --policy within_creator_match_disjoint

The draft deliberately has training authorization off, review pending, no boxes, no verified-empty claim. Repeat for each match/recording and combine sources arrays into one manifest with consistent split policy. Never split duplicate/resize/video/match families across partitions. Creator-disjoint is default; use explicit within-creator match disjoint for one owner and report this limitation.

## Annotate
In any private local box-labeling tool, review source stills before seeing predictions. Record all visible game actor bodies, including markerless bench and visible neutrals only with evidence. Native half-open body boxes exclude nameplates, shadow, tacticians, props and UI. Mark ambiguous/occluded ranges ignore, not empty; partial coverage is diagnostic only. Genuine full-frame negatives require explicit verified absence of board actors. Complete schema fields using generated examples in test_contract.py. Calibration/locked require two distinct independent reviewers and adjudication. Real permission records require basis owner_authorized_recording or explicit_training_license, training_allowed true, actual permission pointer, authorization_review_status explicitly_reviewed, reviewer and scope note. Keep media redistribution false; do not expose secrets.

Run python contract.py reviewed-manifest.json private-images to verify exact single-read bounded source bytes and dimensions, rights review, group separation, exact duplicates and conservative dHash cross-split screening. No algorithm proves independence. Partial diagnostic rows never export for supervised training. The optional private COCO-like export requires --partition train --allow-private-output --ignore-aware-loader. Actual TorchVision v2 intentionally refuses all ignore or unchecked regions because generic frameworks may treat them as false negatives.

Recommended first authorized set: 300–500 distinct native frames from 20–30 documented games or more, varied stage/arena/UI, crowding, sparse planning, neutral, markerless bench and non-board negatives. Split by creator or documented matches, not random adjacent frames. Preserve independent test until calibrated. Larger 1,000-frame benchmark waits for representative real quality and speed.

Fifteen generated contract tests; no real source admission or training.
