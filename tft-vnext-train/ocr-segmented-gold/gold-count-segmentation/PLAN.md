# Gold glyph count and constrained split feasibility (source-only)

Prior segmented reader rejects many unstable projection runs, and exact
frozen default and strict gates are 1.01 (all-withhold). This experiment
does not override production abstention. Compare raw frozen strict-grammar
segmented OCR with two matched learned rescue routes only after its
`unstable_segmentation` reason. No recovery of clipped/missing tokens or
forced geometry certification. Use existing glyph classifier and exact
literal grammar, all ink retained. New count classifier uses 48 balanced
ExtraTrees, depth12, min leaf3, seed170026; 5,000 original generated panels
(seed1701100, independent fresh train generation) with true class invalid0
or total complete literal characters1..5 including comma. Train both routes
on identical rows: small native-size/run-count statistics and same plus
resampled column occupancy/max/mean profile. Existing licensed local
DejaVu/Liberation fonts. Include original procedural gradient/noise/blur,
malformed strings and clipped/occluded negatives. No Riot media.

Candidate split constrained by predicted glyph count 2..5, bounded width
variation, minimum projection-valley cost DP with fixed penalty; reject any
chosen cut whose valley cost >.7. No acceptance if original contrast/edge
checks fail; no alternate split if first DP invalid. Use exact original
18x18 dual glyph representation and frozen MLP; full literal grammar.
Original accepted *raw* projection outputs unchanged. Raw rescue metrics
reported separately from independent calibrated rescue acceptances. Candidate
require frozen raw glyph-confidence product >=.8, learned count probability
grid .6,.7,.8,.9,.95,1.01, minimum 30 exact correct and ZERO wrong or
invalid/hidden rescue on 1,200 new original-renderer stress calibration
panels (seed1702200, train font families). Choose maximal exact count
(tie stricter), otherwise 1.01 all-abstain. No holdout tuning or
claim this finite generated empirical gate proves precision.

Test distinct independently implemented per-character placement renderer
using held-out NotoSans/NotoSerif and OSIFont, new seeds1703300 and 1704400,
800 generated cases each ordinary and compact uneven tracking, exactly known
literal from generator. Both sets contain malformed, occluded and clipped
negatives. Report raw baseline same crop counts vs baseline plus rescue raw
and calibrated rescue counts, wrong visible, shortened four-digit false
accepts, hidden/invalid errors, exact count model accuracy, complete crop
predicate limitations, measured crop reader p50/p95 (shared CPU). Existing
default continues zero accepted; any rescue is exploratory. No generated
example/weights uploaded, no actual current gameplay results.
