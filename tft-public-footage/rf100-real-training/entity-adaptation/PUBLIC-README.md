# Real historical unit localization adaptation
Private research only on 49 verified, openly labeled RF100 historical full-client stills from the source train split. No actual game VOD, live advice, native current-patch claim, private row labels, source pixels, or trained real-data weights in this public aggregate. See parent project source and dataset license.

Manual visual inspection by agent of four selected TRAIN frame reference overlays confirmed that source labels generally bound character bodies and surrounding healthbar/item portions. They are not exhaustive complete-scene labels. An unmatched predicted candidate is therefore counted as an unmatched reference-relative prediction, not proven background.

With feature extractor and proposals kept from the frozen V2 model, a new ExtraTrees class-agnostic marker gate and body-offset regressor were fitted only on 35 source-train stills (315 reference boxes). Training assignment yielded 379 positive marker proposals, 1,450 distant proxy negatives and 207 ambiguous ignored proposals. Thresholds selected on the seven predeclared calibration-date stills only (49 reference boxes): .80 for adapted gate + heuristic body, .50 for adapted gate + adapted body. Derived numeric weights remain private; checksum in aggregate.

Seven unseen, predeclared date-group heldout stills, 48 source body references, IoU≥.50 one-to-one matching:
| Candidate | matches | unmatched pred | unmatched refs | precision* | recall* | F1* |
|---|---:|---:|---:|---:|---:|---:|
| Fixed heuristic |25|83|23|23.1%|52.1%|.321|
| Frozen synthetic V2 full |6|55|42|9.8%|12.5%|.110|
| Frozen hybrid |22|39|26|36.1%|45.8%|.404|
| Real-trained gate + heuristic body |22|22|26|50.0%|45.8%|.478|
| Real-trained gate and body |40|44|8|47.6%|83.3%|.606|

*All metrics label-relative, not fully adjudicated real entities. Real adaptation improved F1 +.202 absolute against frozen hybrid on this small holdout. At IoU .75 the adapted model remains weak (7/48 matched); body geometry is not pixel-perfect. Old benchmark dates overlap these new source-train date families, so older benchmark accuracy cannot be promoted as independent after adaptation. Source match IDs unknown. Code requires locally authorized input manifests/boxes and pinned V2 checkpoint. Running adapt.py creates private derived weights; never use published test labels for threshold tuning.
