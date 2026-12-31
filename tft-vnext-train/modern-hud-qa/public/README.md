# Source-separated frozen modern HUD diagnostics

**The 95% readable-field / 100 ms warm full-frame target has not been met.** These experiments use small static-preview cohorts privately for recognition diagnostics, not training. Listing dates and source context do not prove actual capture date, exact patch, match independence, or native video resolution. No 1,000-frame locked benchmark has begun.

| Cohort / model | Exact / readable | Wrong | Abstentions | Hidden false accepts | Warm p95 |
|---|---:|---:|---:|---:|---:|
| 480×270 active, v1, operational | 0 / 3 | 0 | 3 | 0 / 14 | 80.7 ms* |
| 1280×720 upgraded heldout, v1 | 2 / 9 | 0 | 7 | 0 / 18 | 158.8 ms |
| Targeted shop sample, v1 | 1 / 7 | 0 | 6 | 0 / 2 | 91.9 ms* |
| Targeted shop sample, v2 | 2 / 7 | 0 | 5 | 0 / 2 | 130.6 ms |
| Official staged, manual glyph crop PP complete-token | 18 / 18 | 0 | 0 | not tested automatically | not full-frame |

\* Timing includes substantial fast rejection (zero actual OCR attempts for low-res operational, only five stage attempts for targeted v1). This is not the full eligible-frame gate.

The 720p live cohort contains only nine readable stage fields in heldout. Level and gold require new, genuine own-HUD opportunities. The separate targeted shop cohort was selected for visibility, includes two full and one cropped view, and was unseen by the v2 model developer before code/profile freeze. All nine targeted slots independently agreed between two visual reviewers, seven readable and two cropped hidden. The model v2 did perform 180 actual stage/level/gold region attempts across 30 warm calls; it still abstained on all five readable economy opportunities. Forced diagnostic attempts did not improve accepted outputs. All claims here exclude abstentions from success.

## Reproducible evaluation

- The split is frozen by recorded source and creator group labels before visual labels and prediction. High-raster variants of the same underlying image retain the source group and never count as independent new examples. Uploader aliases, actual game players and clip-parent ancestry are not fully resolved, so these diagnostics are not blanket creator-independent validation.
- Two independent visual readings freeze before prediction. Only exact agreed typed values enter the readable denominator; conflicts are excluded, hidden opportunities tracked separately.
- Prediction runs without truth, verifies exact source/profile hashes, never promotes candidate values to accepted state, and measures actual warmed decoded full-frame calls separately from all-field diagnostic attempts.
- `../code/audit_contract.py` checks complete denominator, frozen split/model/profile digest, valid typed field values, ROI evidence, no game-state promotion, hidden false accepts and latency counts. Its nine generated-fixture unit tests pass.
- The public [aggregate JSON](modern-hud-summary.json) includes no per-source labels, private media, source identifiers or candidate rows.

The manually reviewed staged-crop recognition result is useful evidence that complete-token recognition can work when correct native glyph geometry is supplied. It is not automatic HUD-localization, POV/visibility, current-patch, or live-match validation.
