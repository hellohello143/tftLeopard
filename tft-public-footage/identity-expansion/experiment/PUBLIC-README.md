# Identity support expansion: licensed composite source-train images

This is a successor to the 10-class real-still oracle-crop recognition experiment. It fits only on newly obtained RF100 source TRAIN composite/isolated-unit reference images (original Lukas D. Ringle / Roboflow100 data, CC BY 4.0 stated by publisher and pinned LibreYOLO mirror). Underlying game IP rights remain separate. Private noncommercial research with no raw images, per-image labels or real-derived weights in public repository. No video footage or audio acquired.

## Data and source-family separation

262/262 additional exact image files verified from direct publisher URLs, 31,992,947 bytes. Of these, 260 are composite/isolated-unit examples with manually reviewed evidence of pasted characters over repeated board or random-noise backgrounds, not recorded matches; 2 are genuine whole-client historical stills reserved exclusively for evaluation. All 73 previously seen exact image hashes excluded from new training. No exact image byte/decoded RGB duplicate. Composite train 170 images (407 reference boxes), cal 45 (103), composite holdout 45 (122). Source families split before any image predictions: isolated numeric background index groups assigned to roles; multi-unit picture-N family hashes assigned to exactly one role and selected one variant per family. Source sprites may still be shared across families. Exact crop hashes in all evaluation splits did not overlap the training gallery or calibration crops; that does not establish character-pose, source-sprite, creator or match independence.

Train-only audit quarantined two labels: one isolated filename/identity conflict and one degenerate source bounding box (1×0 native pixels). All other labels are original source YOLO class names and not independently identity-adjudicated. Broad arm supports 59 classes (405 original crops, 2,430 deterministic transformed feature rows). Predeclared stress arm withholds eight lowest supported train classes (ties determined by class-name hash) and trains 51 classes (361 crop examples, 2,166 transformed rows). Fixed full/body color + gradient feature extractor, date/background-family-aware retrieval, regularized logistic regression, and mean-score combination. Threshold selection uses only calibration, never test. Both numeric checkpoints frozen before test.

## Results, by domain

All metrics refer to identity on oracle source reference boxes, not full-frame or end-to-end recognition. “Correct/Wrong/Withheld” compares candidates against source reference labels including OOV; a withheld result is not a correct identity.

| Arm/method | Composite test, 122 boxes | Two fresh-exact real stills, 17 boxes | Previously seen real diagnostics, 48 boxes |
|---|---:|---:|---:|
| Broad retrieval |75/0/47|4/0/13|5/0/43|
| Broad logistic |122/0/0|10/1/6|19/8/21|
| Broad mean-score combination |122/0/0|10/1/6|19/8/21|
| 51-class stress retrieval |70/0/52|3/0/14|6/0/42|
| 51-class stress logistic |103/0/19|4/0/13|14/0/34|
| 51-class stress mean-score |104/0/18|5/0/12|14/0/34|

Composite stress mean-score correctly accepts 104 of 105 known targets, OOV withheld 17/17, supported-class macro-F1 .993. This is a favorable procedural source-sprite reuse domain, not real video. Broad calibration has zero OOV; unknown rejection there is unverified. Stress calibration has 12 OOV and all were withheld by its selected thresholds. On fresh-exact historic real stills the stress mean-score arm accepts five correct identities, zero wrong, 12 withheld (includes all five OOV); macro-F1 .542 and overall coverage 29.4%. Broad mean-score precision 90.9% and coverage 64.7% on those 17 but one wrong. Prior seen-history stress mean-score 14 correct / zero wrong /34 withheld including all five OOV. Real samples are tiny and dates familiar; this is exploratory transfer, not deployment proof.

The earlier 10-class oracle recognition accepted zero after calibration because only 2/49 calibration boxes were supported, an impossible minimum-4 acceptance requirement. This expansion improves candidate availability and supported vocabulary, but new real native/modern independent calibration, open-set challenge data, identity adjudication and end-to-end evaluation remain necessary. No model promoted to trusted in-game decisions.

Public-safe source includes acquisition selection and adaptation code; numerical checkpoints trained on external real/composite image references remain owner-private. Aggregate JSON contains no source row identifiers, per-source predictions, file hashes or raw pixels; private checkpoint checksums are included for integrity. Reproduce only with a rights-scoped local data source under review.
