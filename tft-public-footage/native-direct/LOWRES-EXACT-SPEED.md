# Exact-compute 640 route V3.2 speed experiment

This source-only refactor retains the frozen V3.1 policy and dependencies, stage readbacks, lexical level guard, mandatory source-supported gold/coin logic, original 640 pixel coordinates, unknown fields, and candidate-only status. It is separate from the older native-1280 V3.7 and does not modify any frozen files. No new holdout or previously scored thirteen/eight real 640 data opened, rerun or tuned.

Compute changes: one reused normalized raster instead of repeating its construction on gold fallback; panel gradient calculation uses only the exact corresponding lower 73 rows, including vertical predecessor margin; three-channel maxima computed as equivalent pairwise maxima; proposal scorer caches grayscale union and hint centers, retaining the original scalar quantile arithmetic and deterministic ordering. An earlier combined-array quantile version introduced tiny floating-point score differences and was rejected. No OCR model architecture, checkpoint, thresholds, candidate list or acceptance rule change.

## Exact audit

Nine known live and 16 staged 1280-derived source frames, each in three correlated encodings (plain, JPEG73, brightness70), plus six generated random frames. 81/81 entire output dictionaries bit-identical except elapsed timing and policy identifier (field attempts, values, original-coordinate bounding boxes, evidence and panel eligibility included); 162/162 panel candidate lists exact, both source-raster and normalized input; 243/243 numeric geometry proposal lists including floating-point scores exact. These 75 correlated source variants and six synthetic random frames are not independent gameplay. No score or accuracy claim for new inputs.

## Full-frame speed

Measured six alternating repeated calls per known input/arm, preserving all attempted stage/level/gold work, excluding file decode. Live plain p50/p95 54.007/143.049→46.022/120.115 ms (54 calls/arm); live JPEG73 47.347/106.038→40.698/98.252 (54). Staged plain 52.327/125.284→42.923/111.033 (96); staged JPEG73 43.559/127.852→30.936/89.678 (96). Paired timing shows a speed improvement within these development workloads. The JPEG development cohorts happened to fall below 100ms p95, but the plain ones did not, and representative 95% readable correctness is not established. Do not treat this speed parity as a fresh heldout evaluation or deployment gate.

`lowres_exact_geometry.py` SHA `96c17daaa82a3aa885097449ac2e2c33e7fe36c3a5a4be79c476ad7048e0f4f0`; `lowres_source_v32_exact.py` SHA `703dc49347a68af371b7ceb1235b9189fd6bd549e4324d519725337fdd58d645`. Requires earlier LOWRES-HUD/LOWRES-ECONOMY/STAGE-OCR/COIN-HUD original code and matching private checkpoint/configuration; no protected media, source rows, private weights, or patch-certified capture included. `test_lowres_exact_geometry.py` tests pure generated geometry and rejection without private inputs or checkpoint.
