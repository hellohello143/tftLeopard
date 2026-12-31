# Why the three frozen 640 HUD misses were withheld

This is an error trace, not another pass at tuning. Four previously disclosed, correlated publisher-resized Set 19 preview stills had 9 visible HUD fields (6 baseline exact, 3 abstentions). Only those three abstentions were traced. Rasters, crop coordinates, decoder weights, preprocessing, decision rules and each cached view prediction are hash-bound or byte-verified. We replayed the exact 15 existing view crops, not a grid search. All 15 returned the same acceptance decision and score (tolerance 1e-7). No image, raw text or source-identifying rows are included.

* One stage had 4 proposals: one correct accepted first view and one matching raw confirmation below 0.90; three other first views failed the complete-token grammar. The second view's fixed threshold directly explained the abstention, not a change in the round.
* Another stage had 5 proposals; all five raw first-view strings failed the existing stage grammar, so no second view ran. The trace cannot determine whether the decoder itself or incomplete proposed glyph crops caused invalid strings.
* The one own-level miss had 3 proposals and 5 readbacks. Three raw readings were correct and two wrong; all fell below threshold, including wrong plausible digits on other regions. Relaxing confidence is not established safe.

Each miss had at least one proposal entirely inside the approximate manual field rectangle. That proves proposal availability in the right neighborhood, not glyph coverage or correct proposal selection. Stored paths allow exact replay; measured field/ROI geometry is not an independent viewport receipt.

**Next independent experiment:** On newly frozen current gameplay from a different source, compare unchanged baseline against a predeclared same-field temporal corroboration rule, plus regression controls at round/level changes, cuts and concealed HUD. Measure both abstentions and stale/conflicting candidates. Do not lower thresholds from these three cases. Do not promote, train on, or claim current-video accuracy from this cohort.

`python -B trace.py` replays the recorded crops with the local frozen model, source assets and prior harnesses available. `python -B -m unittest -q` runs generated logic tests only.
