# Supplied-anchor robust local board registration: conditional partial recovery

The existing exact mapper requires full-span indexed reviewed fit/check
centers and validates one DLT against held-back anchors. This experiment
uses its unchanged normalized DLT, hex coordinates, and uncertainty-aware
contact mapping; the new separately staged candidate chooses a fit-only
6-anchor consensus (48 fixed seeded subsets, plus full fit, 4 px fixed
residual, at least 6/70% inliers). It refits one winner, then checks a
disjoint spatially distributed held-back set (all≤4 px and RMS≤3.12 px)
without choosing an alternative from check results. It scores only
fully visible cells with every plane hex corner inside the fit inlier
convex hull. It does not produce deployment positions, ownership, empty
cells or hidden unit locations. It is **registration after supplied
indexed centers/contacts**, not automatic detection/localization in pixels.

## Generated heldout

Separate parametrized perspective dev family (20 scenes per condition)
and heldout random quadrilateral-corner fit family (40 scenes per
condition), fresh seeds, no fitting or threshold selection on either.
All visible contact truth is generated separately from anchor selection;
the actual mapping function receives only noisy point/radius and synthetic
visibility flags. Hidden, dragged and exact boundary controls are never
legitimate accepted cell assignments. The heldout board conditions have
320 visible contact observations each. Table: accepted grids out of 40;
correct / wrong / withheld visible contact assignment counts.

| Condition | Baseline grid | Baseline correct/wrong/withheld | Robust local grid | Robust correct/wrong/withheld |
|---|---:|---:|---:|---:|
| Full clean | 39 | 299/0/21 | 38 | 121/0/199 |
| Partial clean | 0 | 0/0/320 | 40 | 95/0/225 |
| Full, two fit outliers | 0 | 0/0/320 | 37 | 98/0/222 |
| Partial, two fit outliers | 0 | 0/0/320 | 38 | 78/0/242 |
| Wrong independent check | 0 | 0/0/320 | 0 | 0/0/320 |
| Coherent wrong label shift | 34 | 0/252/68 | 40 | 0/115/205 |

Random nonboard correspondences: zero accepted grids and zero false
cells on all 440 negative controls, both methods. There were zero false
cell assignments for 120 hidden/dragged/boundary controls in each board
condition. Dev valid partial clean/full outlier/partial outlier robust
correct 43/40/43 of 160, zero wrong; baseline zero. Dev coherent wrong
shift still wrong 136 baseline and 68 robust of 160.

For valid partial clean/full outlier/partial outlier heldout, median
supported-center reprojection RMSE robust .463/.581/.573 px against
generator truth, mean supported cell count 4.90/8.46/3.95 per accepted
calibration. A median only on the supported accepted region is not the
full lattice. Full clean accepted-grid mean supported cells baseline
26.87 vs robust 10.42; conservative hull greatly reduces coverage.
Full supplied calibration+contact pipeline p95 ~6.11 vs41.14 ms full
clean, robust 66.61/61.85/40.78 ms on the three recovered conditions.
Shared CPU diagnostic, excludes source decoding, image anchor detection
and pixel contact acquisition.

## Important limits and disposition

**HOLD as default/fallback without independently trustworthy anchor
labels and source context.** Robust local fitting recovers some valid
synthetic assignments under missing/outlier fit correspondences, but
throws away substantial coverage on clean geometry and is slower.
Crucially, when all fit and independent-check labels are coherently
shifted by a column, geometry cannot authenticate absolute label identity.
Both methods falsely assigned cells; robust accepted every wrong-label
grid. Heldout supported center median RMSE in that case ~88 px, not a
valid labeled model. The check guard detects contradicting checks, not
a consistent untrue source label. No actual authenticated game labels
or observed independent captures are available.

The candidate assesses one consensus winner by count/RMS, without a
competing-homography ambiguity/tie rejection policy; checks are spatially
distributed but not constrained to lie inside the inlier hull. This is
an isolated generated-coordinate experiment, not a general admission
validator for arbitrary source profiles. Experimental cell hypotheses
are scored only internally; original map_point contact flag semantics
are not elevated into a reviewed source claim. The existing mapper and
all historical artifacts remain untouched. Do not tune on these heldout
results or use inferred support for unobserved units.

## Reproduction

Requires exact matching existing board_coordinates.py (Git blob
3e0c0b95bf109b099c35ea3e18ae9a90a37b5213 on main 327bfee6, SHA-256 pinned
in experiment.py), local NumPy, Python. No images or model artifacts
needed. From repo root with a new output filename:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B \
  tft-vnext-train/board-coordinate-map/board-local-robust/experiment.py \
  --board-dir tft-vnext-train/board-coordinate-map --out /tmp/board-robust-rerun.json
```

Source, plan and aggregate counts/timings only; no raw game media,
per-case observations, weights, unit identities, real-game scores,
current Set19 accuracy or 1,000 screenshot gate qualification.
