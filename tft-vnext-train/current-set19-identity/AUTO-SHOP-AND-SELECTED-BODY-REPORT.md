# Standard-profile automatic shop evidence and fresh low-resolution check

The native profile converts coordinates only for exact 1280×720 and 640×360 rasters, verifies multiple dark divider columns, and rejects flat unsupported scenes. It makes shop crop proposals, never establishes occupancy or board ownership. Price recognition uses a fixed crop, bright text prerequisite, Tesseract complete-token single-character OCR, and no fuzzy extraction. Art and trait icon ranks use pinned local reference assets; a unique matching art+trait+price result is still a review candidate. Seven generated contract tests passed.

## Actual source results

| Cohort | Source count | Exact price | Art exact | Fused exact | False name candidate on explicit empty |
|---|---:|---:|---:|---:|---:|
| Development, native 1280×720 | 4 stills / 3 conservative creators | 16/16 | 14/16 | 16/16 | 0/4 |
| Fresh, native 640×360 | 10 distinct source videos / 2 creators | 18/42 | 19/42 | 19/42 | 0/8 |

Low-resolution source reviewer agreement: 50/50 visible slot states, 42/42 printed names and prices. All 10 real visible shops yielded profile geometry candidates. 24/42 known prices and 23/42 known names abstained; no wrong price or name candidates, no false price on any of the eight explicit empty slots. **No benefit of the fusion on this independent native low-resolution cohort.** Unknowns are not correctness. No tuning, thresholds or code changed after opening the held source set. The native 720 results were used in price ROI development and are diagnostic-only. No low-res result is inferred by downscaling or enlarging the full frame.

Warm frame p95 (including all five art and price attempts, automatic geometry and optional icon fusion; excluding image decode/initialization) was 27.36 ms on fresh 640×360, geometry alone 12.11 ms. Dev p95 varied under shared CPU contention, 65.76–119.59 ms; use grouped rerun for source count. Exact source-patch build and match IDs remain unverified. No trusted new identity emitted.

## Separate selected-body diagnostic

An independently agreed native 20×29-pixel crop in one 640×360 still visibly links a unique selection ring and printed Qiyana. Two reviewers established the link before inference. Original frozen DINO ranked Qiyana **3rd of 94** (top1 miss, top3 hit), one crop and no trusted automatic identity assignment. Crop-only model preprocessing uses the original frozen resize/letterbox method (not a full-frame upsample). This is not representative body/board recognition, exact patch unverified; no second crop selection or threshold tuning attempted.

## Reproduction and distribution

The code expects exact SHA-bound local source consensus manifests and user-authorized media; they are not included. Fetch pinned game references privately via existing reference fetchers; do not ship screenshots, per-slot labels, source provenance rows, game art, private feature cache, or weights. The published outputs contain only the contracts and aggregate diagnostics. Public integration should keep candidate-vs-observation distinctions explicit.
