# Visible placement grid experiment and offline calibration editor

**Production fallback: local clicked anchors.** Open
`calibrate_clicks.html` directly in a current desktop browser. Choose a local
screenshot. Adjust the active viewport if letterboxed, select Fit or Withheld,
then choose a cell and click its center in source pixels. Mark row 0 nearest
the camera and column 0 screen-left. Choose the lateral row-parity pattern
as shown. Click at least six well-distributed fit centers and four distinct
withheld centers across the field. Visible bench interiors are optional
separately clicked four-corner polygons, indexed left-to-right by side.

Download the source-bound JSON profile and verify it before using it:

```sh
python validate_clicked_profile.py screenshot.png --profile calibration.json --private-local
```

This checks exact file SHA/decoded raster size, active viewport, disjoint
fit/check centers, projective orientation and held-back residuals.
It never decides view/owner, phase or occupancy. A passing profile can be
used with the existing board mapping and Atlas export CLI. The editor is
offline and has no upload endpoint, telemetry or outside assets. Browser
JavaScript SHA-256 is used only for matching exact source bytes.

## Experimental blue placement-grid candidate (not enabled by default)

`detect_visible_grid.py` uses a fixed, rounded 7×4 near-default camera prior as
the search envelope, then tries to refine it against distributed local
cyan/blue strokes. A broad uniform dark lower-panel cue is independent
evidence that the placement overlay may be present; it is not OCR and does
not classify a game phase. Tests with initial versions showed that broadly
blue arenas and combat effects can masquerade as grid lines if this context
and distributed contrast are not checked. Geometry is candidate-only even
when the gate accepts; there are no unit, owner, bench or time claims.

```sh
python detect_visible_grid.py screenshot.png --viewport 0 0 1280 720 \
  --private-local --private-output candidate-only.json
OPENBLAS_NUM_THREADS=1 python -B -m unittest -v test_visible_grid.py
```

Both visible overlays in development qualified under the final narrow gate;
four real no-grid development controls withheld. On one predeclared
source-separated 1280×720 current preview, the frozen detector returned 28
candidates and 11/11 reviewed held-back centers were nearest the expected hex.
**It failed the predeclared geometric-accuracy criterion:** fitted RMSE was
10.27 px, worse than the 7.45 px fixed prior and above the 9 px requirement.
Median fitting time was 1.11 s with five runs, excluding decoding. This is
not a qualified automatic calibrator, generic new-arena claim, independent
match test, or fallback for an unhighlighted board. The source had been
seen for a separate manual diagnostic, but the frozen detector received only
pixels and viewport, not that reference geometry. No later locked gameplay
images were touched.

Four generated regressions pass. The editor's actual JavaScript selection,
viewport, coordinate scaling, exact SHA, bench and download logic was
exercised through a local browser-API shim on the distinct-source 1280×720
raster. Its exported clicked profile passed the Python validator: 28 board
cells, 10 fit and 11 withheld centers, 2.68 px withheld RMSE, one optional
bench slot exercised. A full Chromium test was attempted but the installed
launcher did not have a browser binary; do not describe the shim as a
browser rendering test. `smoke_click_workflow.py` can exercise it with Playwright
and a working Chromium binary.

Release only original source, generated tests, locally reusable editor, and
source-free aggregate. The profile, exact source, per-anchor values and
private overlays are not included.
