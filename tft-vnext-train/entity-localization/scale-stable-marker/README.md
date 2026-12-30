# Nominal-width body projection (rejected replacement)

The old marker adapter scales estimated champion height with the width of its
colored health segment. This experiment holds the estimated full bar width
stable under partial depletion. It tests a **box geometry** change, not a new
marker classifier, with one candidate per original marker.

[Multi-cohort audit](public/korean-extension.json): 12 to 19 of 55 reference
bodies matched on five same-creator guide screenshots, but 30 to 20 of 221 on
eighteen mixed full boards. The new Korean creator-cropped pair (14 selected
positive body regions, one VOD) drops from 8 matched to 1 with the same 23
candidates. Cropping violates the raster-scale assumption. A separate BoxBox
19.2 / 19.2B pair had only one original marker candidate and zero matches
under either rule (five visible reference bodies on one image, none on the
other). Changing the size of existing boxes cannot recover missing markers.

No method tuning or fitting used private screenshot pixels. Retain the original
marker geometry by default. No candidate is an identified champion or a
verified board position. All counts are against incomplete manually reviewed
source-local boxes; unmatched does not mean proven false positive.

Run `python -m unittest -v test_stable` here. The research evaluation runner
requires the existing private source and reference files; this directory ships
only original code, tests and aggregate metrics.
