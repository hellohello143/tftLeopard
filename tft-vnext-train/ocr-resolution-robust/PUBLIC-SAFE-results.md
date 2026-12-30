# Synthetic resolution robustness: results, not a production promotion

Synthetic-only adaptation, no game screenshots/private real weights used for fitting. 90,000 generated train observations, next regression images already seen/diagnostic only. Native examples manual crop and visibility review; no game patch/match identity.

## Independent synthetic test (Latin Modern stressed renderer; 6,000 per field)

| Field | Prior accepted precision / visible-correct coverage | New default | New strict | Prior → new negative false assertions |
|---|---:|---:|---:|---:|
| stage | 78.96% / 51.84% | 91.23% / 56.72% | 97.47% / 43.31% | 77 → 1 (strict 0) |
| level | 89.13% / 41.00% | 94.99% / 65.22% | 99.13% / 57.53% | 47 → 53 (strict 11) |
| gold | 78.11% / 47.22% | 96.85% / 31.50% | 98.29% / 24.71% | 230 → 28 (strict 12) |

Stress training substantially improves selective precision and synthetic confidence calibration. It does not uniformly improve coverage. Gold default is notably over-conservative; it is not a gate winner. Synthetic exact-candidate isotonic calibration is not a real TFT probability.

## Seen real-still regression (actual correct / visible; abstentions count as misses)

| Diagnostic | Prior | New default | New strict |
|---|---:|---:|---:|
| seen_initial | 28/32 correct; 1 wrong; 3 abstain | 23/32 correct; 2 wrong; 7 abstain | 17/32 correct; 0 wrong; 15 abstain |
| seen_fresh | 27/32 correct; 3 wrong; 2 abstain | 26/32 correct; 1 wrong; 5 abstain | 20/32 correct; 0 wrong; 12 abstain |
| seen_real_adaptation_holdout | 17/21 correct; 0 wrong; 4 abstain | 18/21 correct; 0 wrong; 3 abstain | 16/21 correct; 0 wrong; 5 abstain |

Three privately permitted 1920×1080 Chinese UI example stills were independently manually/visually reviewed by two agents; exact agreement on 9/9 labels/visibility. Five visible, four hidden. Prior native candidate 5/5 correct, new default 4/5, strict 3/5; all arms withheld all four hidden crops. Unknown patch/match, manual native glyph crops only, no training and no media distribution.

Warmed manual-native-ROI OCR (predecoded frame, extract 3 reviewed glyph crops and infer) p50 2.66 ms; p95 5.0 ms. This excludes automatic HUD localization, POV/hidden-state inference and frame decode; **not** a legitimate full-frame CPU timing gate.

**Real deployment gate: not met.** No genuinely source-separated reliable >=95% actual correct/readable benchmark with abstentions counted as misses, and no verified <=100 ms warmed automatic full-frame inference. Do not promote these weights or proceed to the locked 1000-image benchmark until the required gate is independently demonstrated. Preserve better prior/private research checkpoints; these new synthetic weights are only a complementary robustness experiment.

No real images, raw samples, font binaries, private adapted weights or per-source predictions are included in publish-safe artifacts.
