# Real historical oracle-crop unit identity recognition (research only)

A new experiment separate from entity localization. Fit an identity recognizer on source body reference boxes, not predicted boxes, so the result isolates recognition from localization. Private RF100 historical train-source still subset: 35 train frames, 315 source train boxes. Whole filename dates held apart between train, calibration and test; unknown match/creator identities and same-era data prevent strong generalization claims.

## Training and support

47 source-named classes in training; fixed eligibility requires at least six original reference crops and at least two crops in each of two training date groups. 10 classes meet it. Manual visual inspection by agent of supported-class train montages identified two obvious possible conflicting identity labels; quarantined without assigning new identities. Final 144 original gallery crops, five procedural transformations for the classifier (720 feature rows, not new real examples), no test or calibration images used during fitting. Unsupported classes are out-of-vocabulary. Both classifiers use body crop after removing a fixed upper marker band, color histograms, gradients and coarse spatial features. One retrieval model uses date-balanced nearest gallery prototypes; one learned regularized multinomial logistic classifier. Numeric-only private checkpoint; no original or real-derived weights in public repo.

## Open-set result: blocked by calibration support

49 calibration reference boxes, only two in supported vocabulary and 47 OOV. Predeclared calibration acceptance needs at least four candidates, 80% precision and at most 15% OOV false acceptance. With only two known labels, this cannot qualify. Both modes therefore freeze withhold-all. No threshold lowered after seeing test.

Seven heldout reference screenshots produce 48 body crops: 19 known, 29 OOV; seven supported classes present. The following forced top-k numbers are diagnostic rankings among known labels, not safe model predictions.

| Method | Raw known top1 | Raw known top3 | Raw known top5 | Accepted coverage | OOV withheld |
|---|---:|---:|---:|---:|---:|
| Date-balanced retrieval |12/19 |15/19 |18/19 |0/48 |29/29 |
| Learned logistic |14/19 |17/19 |18/19 |0/48 |29/29 |

Forced closed-set macro-F1 on the seven known test classes: retrieval .574, logistic .775. Operational macro-F1 over the supported classes present is zero and accepted precision undefined because the models emit zero final identities. These rankings do not justify a capacity or accuracy claim; 29/48 heldout labels were outside the learned vocabulary and no independent identity expert verified reference classes. Aggregate results include anonymous date-group and reference box area summaries; no actual dates/source files/row labels. The improved real entity localizer should not be treated as an identity recognizer. Next step: targeted acquisition of independently sourced known-class and OOV validation crops before moving thresholds, expand class support across multiple dates/matches, and independently adjudicate source identity noise. All historical content and real-trained weights remain private.
