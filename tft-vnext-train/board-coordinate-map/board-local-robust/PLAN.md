# Robust local registration on supplied synthetic anchor correspondences

Existing exact reviewed mapper uses full-span fit/check anchors, one DLT fit.
Prior automatic blue grid and arena registration are separate routes. This
experiment isolates registration after supplied indexed center correspondences,
including partial visible board and fit-only outliers. No pixel anchor or
unit/contact detection, no game artwork, no actual independent live accuracy.

Baseline exact board_coordinates.py calibrate and map_point. Candidate uses
the same normalized DLT / hex geometry / map_point, fit-only fixed seed
48 six-anchor subset proposals plus full fit. Require at least 6 and 70%
fit inliers within fixed 4px, choose largest consensus then min RMS, refit
on those inliers, never retry model using independent check outcome.
All 4+ independent checks must be within 4px, their RMS≤3.12px, spatial
spread. Enforce full lattice orientation/horizon and geometry well-conditioned.
Only use fully visible cells whose entire projected plane hex lies within
the convex hull of inlier fit anchors (not extrapolated), independent check
residual margin and original inverse-contact uncertainty. No deployment,
owner, occupancy or unobserved position export. Local support conservative.

Generated dev source family parametric perspective (seed1831100),
fresh distinct heldout quad-corner perspective (seed1832200), 20 and
40 cases per condition, fixed parameters above; no tune on dev or heldout.
Conditions: full clean, partial visible clean, full fit outliers (2),
partial fit outliers (2), corrupted independent check, non-board random
correspondences, deliberately coherent one-column shifted fit+check label
alignment. The coherent wrong-label case explicitly tests identifiability
failure even with mutually consistent checks; cannot establish correct
labels by geometry alone. Each case uses disjoint supplied indexed fit and
check centers; hidden cells omitted. Generated visible contact points for
multiple units, unsnapped varied small within-cell offsets and known
radius. Negative hidden/no-contact and dragged controls and exact
cell boundary observations. Contact truth never included in predictor.
Measure registration accepted/withheld and all accepted-lattice center
RMSE versus true geometry (diagnostic only), visible contacts exact/wrong/
abstained, negative false cell outputs, supported cell counts, calibration+
complete mapping p50/p95 grouped. No threshold selection and no claim this
provides actual source registration, automatic detections or review proof.
No images, weights, per-case or source identities or current TFT claims.
