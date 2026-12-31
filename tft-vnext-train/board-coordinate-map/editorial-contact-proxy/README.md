# Contact proxies on a real bench: a negative result

Compare the prior seven approximate visual support references on the same disclosed 1024×576 editorial preview. These are coarse single-rater support annotations, **not true anatomical foot-contact labels**. This is one shared development source; no novel holdout or live-patch qualification. The earlier nine pad traces remain frozen. The fixed candidate definitions were committed in the local protocol before running the detector.

The unchanged cap16 thumbnail-ridge body proposals covered all 7 bench references by global one-to-one IoU≥0.5 association against all 14 visible body references (10 overall matched). No per-image offset, rank tuning or predictive pad information was used for association. The six unmatched predictions and four unmatched references outside the bench remain unknown; no precision estimate.

| Point source | Mean absolute x/y error, delivered px | Signed mean y error | Median Euclidean error | Correct at r8 / r12 |
|---|---:|---:|---:|---:|
| Approximate manual support reference | 0 / 0 by construction | 0 | 0 | 7/7 / 5/7 |
| Manual rough box center | 2.50 / 11.93 | -11.93 | 11.67 | 4/7 / 1/7 |
| Manual rough box bottom | 2.50 / 10.29 | +10.29 | 11.18 | 1/7 / 1/7 |
| Frozen predicted box center | 4.79 / 11.36 | -11.36 | 13.01 | 3/7 / 1/7 |
| Frozen predicted box bottom | 4.79 / 12.43 | +12.43 | 13.12 | 0/7 / 0/7 |

Every other point was withheld, not assigned to a wrong pad, at both fixed radii. Restricting inspection to two figures whose lower-leg support looked clearest gives oracle 2/2 and 1/2; machine center 1/2 and 0/2; machine bottom 0/2 and 0/2. Even these two lack independent verification of contact or stationarity. The five remaining approximate references may reflect clothing, shadow, weapon, crouch or partial foot obstruction. Positive y error means a proxy lands too low in the raster. The strict disk-inside-polygon condition explains why even lower mean point distance does not guarantee a safe pad hypothesis.

**Conclusion:** Do not replace centers with bbox bottoms and claim solved board positions. Here the existing bottom convention performs worse at the fixed uncertainty margins despite successful body association. The ridge anchor is a health-bar peak and the native marker pathway outputs the same bbox-bottom heuristic, not a measured physical foot point. No independent detector support point was available. Nothing is promoted.

**Next test:** Acquire source-separated, native-resolution recent planning/bench stills with clearly visible pads, including occluded, airborne, moving and shadow/effect-only controls. Have two reviewers independently mark contacts and unknowns, freeze disagreement adjudication and geometric margins before predictions, then benchmark the exact fixed baseline versus a separately trained lower-support/keypoint estimator. Report missing and unknown counts, x/y error on agreement-eligible pairs, pad-level abstentions, and false assignments for controls. Use separate source families and repeat in distinct skins; don't learn offsets from this single diagnostic.

Private replay: python -B audit.py. Generated contract tests: python -B -m unittest -v test_audit. Only the explicitly listed code, protocol, notes and aggregate are shareable. No media, per-frame rows, contact truth, raw predictions or external weights.
