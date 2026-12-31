# Static anchor scale and ratio feasibility

Five predeclared profiles on the unchanged v2 stride32/32/64 FPN lattice. Source and crop hashes matched for all ten previously scored partial diagnostic frames (108 selected body boxes). Only static anchor overlap is measured, not detector accuracy: learned proposal regression and RPN best-anchor forced positives can recover objects with weaker initial overlap. No game inference, fitting, retraining or new data.

| Static profile | Number of anchors | Best IoU ≥.50 (of108) | Best IoU ≥.70 (of108) | Medium ≥.50 (of40) | Bench ≥.50 (of8) |
|---|---:|---:|---:|---:|---:|
| Default octave | 24,300 | 68 | 9 | 16 | 4 |
| Shifted octave | 24,300 | 68 | 9 | 16 | 4 |
| Dense half octave | 43,740 | 78 | 13 | 25 | 6 |
| Compact level half octave | 14,580 | 78 | 12 | 25 | 6 |
| Shifted octave + denser ratios | 40,500 | 73 | 9 | 19 | 4 |

The smaller octave alone adds no ≥.50 overlap. More closely spaced scales appear more useful than merely reducing the lowest anchor size on these old sources. A level-specific compact profile obtains the same ≥.50 count as the larger dense half-octave profile with **40% fewer** anchors than the original (14,580 vs 24,300), although its ≥.70 count is one lower than dense. This is a promising parameter-efficiency hypothesis for a **future independent supervised test**, not a selected or deployed detector. None is promoted or selected using this old partial diagnostic set. The compact profile deliberately shares one anchor count across all feature maps, compatible with the shared head; maps 0 and 1 still have the same actual stride, not true fine-scale pyramid levels.

| Profile | Float32 anchor + raw RPN output bytes | Generated anchor + RPN p95 ms |
|---|---:|---:|
| Default | 874,800 | 19.069 |
| Shifted octave | 874,800 | 19.486 |
| Dense half octave | 1,574,640 | 19.041 |
| Compact level half octave | 524,880 | 18.419 |
| Denser ratios | 1,458,000 | 18.946 |

Memory accounts only for anchor coordinates and raw RPN logit/delta tensors, 36 bytes/anchor, not actual peak memory. Timing uses frozen features from a generated zero tensor with a randomly initialized RPN head, one CPU thread, ten warmed calls per arm after two warmups and interleaved rotated order. Actual head and anchor shapes were verified; default anchors matched v2 exactly. No source images were passed through the network. These small, similar timings omit preprocessing/backbone, proposal filtering and NMS, ROI head, identity and downstream work. They do not demonstrate throughput gains.

## Next work

Keep the current default unchanged. Once approved native body data are independently reviewed, compare these predeclared anchor profiles under the same split, weights initialization scheme and training budget, and separately treat stride8 center+offset vs current MobileNet FPN as a distinct architectural ablation. Static anchor overlap and single-slot center target collisions are different questions; no use of ground truth at inference. Prior center-stride audit found no label-cell collisions at strides4/8/16, only eight nearby reviewed neighbors, and no selected body boxes with minimum native side <16px. The actual small and crowded gameplay coverage gap remains unmeasured. Add supervised accuracy, calibration, small/crowded and bench/field metrics and genuine end-to-end latency before any claim of improvement.

Run python -m unittest -v test_profiles; python audit.py. Requires the pinned sibling v2 local Torch CPU environment and exact previously reviewed private source ledgers. Only aggregate report, source code and generated geometry tests are in the allowlist; no actual imagery, private labels, weights or row predictions.
