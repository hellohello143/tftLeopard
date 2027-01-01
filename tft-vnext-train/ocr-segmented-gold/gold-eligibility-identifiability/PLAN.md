# Complete-token eligibility: image-only ambiguity and trained controls

A crop can be consistent with a complete short literal or the exact
same pixels cut from a longer literal whose extension is outside the crop.
Tests distinguish observable edge clipping from hidden extension, do not
infer missing digits, and do not treat a crop-based confidence as proof of
full source extent. Existing segmented-gold default and strict thresholds
are frozen at 1.01 (all-withhold); raw OCR below is diagnostic only.

Two actually fitted 48-tree binary ExtraTrees classifiers (balanced classes,
depth12, leaf3, seed181026), same 5,000 fresh generated original-font
whole-literal renderer panels (seed1811100). Target complete visible token
versus incomplete/not visible by synthetic construction. Training cases
randomly complete, clip through last glyph, opaque occlusion, or no token
(50/25/15/10 target mix); only valid digit strings, no semantic grammar
guess. Candidate features small 12 edge/geometry/projection-run statistics
vs same + 48 resampled profile values. Compare explicit edge-support rule
(min 1-pixel ink margins both sides, contrast≥22, edge occupancy≤.17)
and both learned heads at predeclared probability .90. No threshold search.
600 separate fresh original-renderer diagnostic calibration panels
(seed1812200) only, no selection. Independent manual glyph-layout renderer
using heldout Noto/OSI font families, new seeds1813300 (normal800),
1814400 (compact800), same independently generated control kinds. Compare
whole-token eligibility complete coverage, mistaken incomplete acceptance,
abstention, breakdown by negative kind and complete prediction p50/p95.

Fresh 240 exact image-equivalence pairs (seed1815500), prefix length1..3:
(A) complete short token crop and (B) longer source composition with
actual appended generated digit entirely beyond crop; same crop rectangle,
same aspect and no independently verified full-token extent in either.
Check byte identity and SHA, same pixels fed twice, no derived hidden
value revealed to predictor. Compare acceptance on both sides, pair-level
equality and raw short-true-correct vs cropped-long false assertions from
frozen OCR (original default still zero accepted). Mathematical safety:
on these paired identical inputs, any deterministic accept of A necessarily
accepts incomplete B, regardless of learned features or confidence; zero
false accept entails zero complete coverage of this ambiguous subset.
An independent source-envelope support requirement with unknown extent in
BOTH pairs abstains both; it has no oracle label or hidden reconstruction.

All labels generated and exact by construction. No prior holdouts used,
real footage or modern gameplay inference; output aggregate source-only.
No model weights, fonts, images, crop pixels, per-pair IDs or per-case values
published. No default promotion; separable examples cannot resolve the
exact-equivalent subset.
