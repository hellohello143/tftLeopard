# Four-slot native stride8 center-head prototype (generated-only)

A separate optional architecture, not a replacement for the original one-slot model, current default or the three-arm real-comparison workflow. This addresses the generated structural assignment case where many independently reviewed bodies share the same stride8 cell; the one-slot encoder deliberately rejects the entire image rather than silently overwriting one target.

The exact existing lightweight stride4/8/16 fusion and native pad16 raster are reused. Four class-agnostic slots/cell output independent center logits, two fractional center offsets and two log-size values each. Deterministic within-cell assignment sorts by center y, x and then bbox; source review order has no effect. This is merely a convenient target slot index, not identity, unit instance continuity or physical occupancy. Reject duplicated exact body rectangles and >4 bodies within one cell before optimization/output. Unoccupied slots are negatives only on fully reviewed exhaustive pixels under the unchanged sealed source training contract; padding-only cells masked. No partial-label admission or pseudo labels. Four slots was frozen before running based on the earlier artificial 12-box/4-cell collision pattern, not real-game fitting.

Inference candidate path ranks individual slot/cell logits by score with deterministic tie order, decodes bounds in native source coordinates and clips to native raster. No local-max deletion or cross-slot NMS, because adjacent slots may be genuinely distinct. Conversely overlapping or duplicate candidates may appear; slot indices are not physical objects or counts. All emitted proposals are unreviewed; identity/owner/cell null and occupancy unknown. Existing scene-unknown abstention and architecture-specific sealed calibration remain. Future real supervised architecture evaluation needs duplicate handling and calibrated detection performance, not just target capacity.

## Structural generated tests

| Prior explicit artificial geometry | One slot encoded | Four slots encoded |
|---|---:|---:|
| Normal/tiny single body | 1 each | 1 each |
| Two border boxes | 2 | 2 |
| Nearby distinct boxes in different cells | 2 | 2 |
| Two distinct bodies in same cell | Entire source refused | 2 |
| Nested same-center distinct boxes | Entire source refused | 2 |
| 12-body crowded artificial pattern | Entire source refused | 12 |
| Deliberate 6 bodies in same cell | Entire source refused | Entire source refused |
| Duplicate exact rectangles (invalid annotation fixture) | Entire source refused | Entire source refused |

Subpixel stress fixtures are math-only outside actual reviewed integer source-label admission; neither is evidence of subpixel detection. Generated decode construction uses known target values solely to test reversible software geometry (all 12 crowded target boxes recovered by tolerance-1px one-to-one matching), not actual model inference. Same-center/collision case capacity does not establish representational sufficiency, stable slot ordering across time, learned assignment quality or true real-game crowded behavior.

On one generated zero 640×360 input, one-slot model has 94,645 parameters and 73,600 raw head-output bytes; four-slot 95,380 parameters (+735) and 294,400 raw head-output bytes (4×). The feature fusion stays unchanged but decode candidate population can grow substantially and no real or generated latency claim is made. Actual deployment precision, duplicates, calibration and inference speed require separate real evaluation.

## Verified generated software workflow

    python -m unittest -v test_multislot
    python structural.py
    python smoke.py private/generated-smoke

Seven unit tests pass for deterministic input-order assignment; target capacity and border/padding; explicit duplicate/overflow fail closed; 12-target constructed decoder; finite backward; generated-only gate and incompatible v1 metadata refusal. Original v1 regression suite re-run, five tests passed, unchanged code hash. Six fully original tiny procedural fixture images now include four manually created distinct squares in one native grid cell on positive frames. Actual CPU optimizer step, checkpoint save/strict reload, sealed calibration, locked software smoke, raw candidate path and unknown-scene abstention exercised with only these generated inputs. No generated metric reported as performance.

This additive CLI currently **does not allow real training**: source receipt must be generated-only before any training split open, as well as unchanged v2 full/exhaustive source group, positive+negative, independent calibration/locked and ignore-region gates. Fresh random initialization only. New architecture descriptor hashes include the exact shared v1 feature code and new multi-slot head code, with distinct model/calibration/locked format and strict checkpoint loading. Any future authorized real variant must be separately reviewed, integrated into frozen matched-comparison protocol after rights/exhaustive data availability and validated beyond this software smoke. Existing v1 and anchor defaults unchanged. Source-safe package includes source, generated fixture/test code and aggregate geometry/software smoke only, no actual checkpoints, media or labels.
