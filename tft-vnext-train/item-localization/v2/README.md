# Separate learned item slot rejection (V2)
Frozen original V1 proposal model plus a binary ExtraTrees acceptance classifier.
No canonical slot state or catalog identity is emitted, and no real pixels were
used for training. Synthetic scene shapes and corruptions are first-party
procedural visuals. Candidate ranking greatly improves accepted precision at
substantial visible coverage cost.

Training 180 scenes / independent calibration 55 / independent changed
corruption test 80. Calibration-chosen cutoff 0.85. Evaluation jointly requires
correct visible state and IoU >= 0.5. Full candidate pipeline p50 ~262 ms, NOT
the full-frame HUD CPU gate and not production speed.
See training.json and evaluation.json for breakdowns.

Dependencies and frozen V1 weights in parent item-localization lane. Run
python train_rejector.py then python evaluate_rejector.py for reproducibility.
Do not tune on changed test seeds; further development needs a new calibration
and test split. Private synthetic model may be delivered to owner separately;
no external art or row-level external samples bundled.
