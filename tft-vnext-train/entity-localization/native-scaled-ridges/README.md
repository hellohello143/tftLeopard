# Native-raster body candidate CLI: retain halfscale ridge
Run python highres_frame.py frame.jpg --scene board_verified, default halfscale resolution path plus original-pixel ×2 projection and cap8. Optional --method native_scale executes the directly scaled ridge operator. Source SHA is from exact file bytes. Output carries half-open original coordinates, frame-scoped candidate keys, unverified bottom-center anchors and unknown unit/holder/cell/occupancy. Explicit caller-supplied scene (default unknown abstains); no automatic scene verification or deployment inference. Supported raster exactly 1280×720.

## Second, fresh six-source high-resolution validation
Six independent body-localization VOD files not previously scored in earlier lowres or highres cohorts. Other semantic fields reviewed by separate project workers were not used for source-only body labels. Manual review froze 71 visible plausible body boxes (57 clear, 28 local bench, 56 visible contact points), including distinct partial/effects-obscured references. Native source/crop hashes verified. Source-level incomplete annotations; no identities or occupancy.

| Method | Matched / 71 at IoU≥.50 | Proposals | Clear / 57 | Bench / 28 | Decode-to-proposals p95 ms |
|---|---:|---:|---:|---:|---:|
| Prior native marker | 12 | 62 | 8 | 3 | 94.7 |
| Unchanged halfscale top8 | 25 | 48 | 19 | 6 | 85.1 |
| Direct normalized native top8 | 26 | 48 | 19 | 5 | 158.8 |
| Unchanged halfscale top16 | 35 | 96 | 27 | 9 | 71.3 |
| Direct normalized native top16 | 35 | 96 | 26 | 8 | 163.2 |

Native rule uses same normalized geometry and thresholds, kernel length/offset and local maxima radii scaled ×2; discrete filter sampling differs, not bit-identical. No fitting. Do not promote full-resolution arm: negligible gain and considerably slower. Halfscale top8 remains a useful optional candidate queue, still misses 46 of 71. Conditional matched-contact residuals are not hex/occupancy accuracy (different matches and raw body extent). Original-source geometry-only CPU.

## Complete CLI timing over both separate six-source cohorts
12 existing reviewed stills, 48 warm paired calls per arm including file read, SHA, decode, geometry and full JSON serialization. Identical outputs per source across repeats, 96 candidates per arm. Halfscale p50 40.86ms / p95 70.47ms, native p50 102.01ms / p95 166.95ms. No OCR/identity, no real-world 95% or full state latency claim.

Run python -m unittest -v test_native_scaled for four generated interface/regression checks. Actual drag-grid CLI smoke returned eight unknown candidates. The two aggregate replay scripts depend on locally authorized input manifests and existing original modules. No source media, annotation rows, model binaries or per-source labels in public allowlist.
