# Additive language-agnostic row segmentation: rejected candidate

This source-only, opt-in geometry study uses existing own-shop source bounds. It defines a fixed low/high neutral-ink support mask, high-support row runs, low-support complete extents, clear edge margins and up to three deterministic trailing one/two-run suffix splits. There is no OCR-based crop selection, locale-based geometry, relaxed parser, new threshold fit, or arbitrary source-window widening. Original hypotheses remain; the proposed row hypotheses are additive. The alternate full-frame JA route retains prior optional source-locale verification, shop gate, exact lexical parser/conflict behavior and independent digit readback. Neither alternate route is a production model.

## Controlled complete-ink and lexical evidence

The 188 fixed clean-canvas generated oracle cases are identical to the previous experiments; no newly generated font/size/codec combinations. Exact complete label and digit ink coverage is a geometric metric and independent of OCR. Lexical exactness uses retained official v5 mobile compact, not actual full-field admission. Results:

| Generated group (36 each) | Old complete whole+digit ink | Expanded complete whole+digit ink | Known crop lexical exact | Old proposed lexical exact | Expanded proposed lexical exact |
|---|---:|---:|---:|---:|---:|
| English | 34 | 34 | 26 | 26 | 26 |
| Traditional Chinese | 36 | 36 | 0 | 0 | 0 |
| Japanese | 26 | 26 | 20 | 10 | 10 |

Traditional Chinese additionally has 11 supported alternate-prefix/same-numeral lexical outputs on both oracle and proposed crops, unchanged. Zero lexical false labels on all 80 fabricated negative controls for both proposal arms. New hypotheses add 41 English, 39 Traditional Chinese, 23 Japanese and 69 negative candidates but **no complete positive row coverage and no lexical improvement**. Negative controls have more geometry proposals (whole-ink coverage 48→64) without more lexical admissions; no general false-positive-rate guarantee.

Post-experiment attribution (geometry_bounds.py) of the ten missed Japanese rows finds all ten at generated 10-pixel text height; eight digit starts are beyond the existing +42 horizontal slot bound, four whole-label right edges beyond +54 search boundary (overlapping counts). Hence the source slot/envelope, not simply connected-column grouping, is a plausible separate bottleneck in this artificial layout. Do not widen production source ROI based on synthetic label dimensions: adjacent live UI semantics are unknown and require independently annotated actual source locations. No claim about previously held-out real Japanese screenshots.

## Historical-development full-lane result

The same 63 correlated prior cases from explicit locale audit, with labels inserted on two historical developmental backgrounds and seven prior hidden observations with artificial locale metadata. Compare the **rejected prior explicit-JA route** to this extension, not production model. Known JP 0/6 proper labels in both, no independent digit attempt. The new candidate produced **zero additional unique proposals in all 63 full-frame cases**. All 20 artificial malformed cases and seven old hidden observations withheld, all 18 proper non-JP or missing-hint baseline records exact, 126 stage/gold records exact. Deliberately wrong bound JA hints still withhold two otherwise correct baseline EN/TW values from the original semantic guard; geometry change does not fix that prior issue.

First balanced warm full-frame run with two repeats per arm: proper-JP group p95 114.944→142.336 ms (12 each), all bound JA group p95 114.944→127.335 ms (90 each), medians 89.285→89.017 ms for the full JA group. These are noisy dev diagnostics, no speed gain, no live qualification. Both latency and recognition target remain unmet. Keep default unchanged.

Second independent full-frame run exactly replicated all outcome and audit counts and asserted **all 63 complete records exact**, aside from elapsed time. Proper JP p95 117.497→129.475 ms, JA group p95 110.918→115.531 ms. No model gain.

## Reproduce and next

Run `python -m unittest -q test_rows` (six geometric/mode/input unit tests). `python generated.py` replays fixed artificial oracle crops, `python geometry_bounds.py` computes post-study bound diagnostics, `python full_lane.py` repeats the prior development-only generated substitutions. The latter requires existing private old development material, official verified local model and existing readers, fonts and public source dependencies; no additional sources retrieved. No actual pixels, raw records, predictions, external model assets, or per-source names in this packet. Only actual authorized source-level crop/locale annotation can establish whether the broader geometry is valid; then independently evaluate that candidate on new disjoint source families. Consider visual ROI calibration separately from locale and label reader selection.
