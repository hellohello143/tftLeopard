# Four Set19 prelaunch editorial stills: cold partial geometry baseline

Four previously retained publisher editorial preview rasters, all delivered 1024×576, one conservative source creator/session family, prelaunch. Capture-native size and actual current patch not verified; source rights unclear; private diagnostic only. Blind manual coarse boxes were frozen before body predictions. Independent preprediction visual inspection of all rectangles confirmed plausible body support for the 38 marked visible examples, but no full-frame completeness. Three partial refs: one healthbar-only (mixer) excluded from body geometry scoring; two actual visible fragments (akali-unlock) included only in secondary. No independently redrawn boxes or new labels, no known identity, ownership, deployment or occupancy. Underlying editorial source coordinates/images not exported.

Unchanged thumbnail-ridges-fast accepts native 16:9 480–800px widths; these 1024 previews are outside direct route. Whole delivered raster deterministically bilinear-normalized to 640×360, unchanged ridge score/cap/NMS run there, restored to original delivered-pixel boxes by round ×1.6. **Not** a validated viewport/native/current-live pipeline claim. No crop or viewport inference; no tuning.

| Candidate cap/frame | Total hypotheses | Primary visible IoU≥.50 | Visible center≤12px | Visible board IoU | Visible bench IoU | IoU unmatched unknown |
|---|---:|---:|---:|---:|---:|---:|
| 8 | 32 | 20/38 | 20/38 | 8/21 | 12/17 | 12 |
| 16 | 64 | 29/38 | 27/38 | 13/21 | 16/17 | 35 |
| 40 | 159 | 31/38 | 30/38 | 15/21 | 16/17 | 128 |

IoU and center distance use independent maximum-cardinality one-to-one matches. Board/bench are subset rematches, not an exhaustive occupancy score. Secondary 40 refs including two partially visible body fragments: IoU21/40,30/40,32/40 respectively, one of two fragments matched at all caps. The primary cap16 visible-geometry fraction 76.3% is descriptive on four correlated editorial stills; no real precision from incomplete references, no identities or body inventory truth. Unmatched hypotheses unknown. Additional cap40 proposals recover only two more primary matches while dramatically expanding unmatched reference-relative proposals. No default change.

12 warmed full file read/decode/resize/geometry/restore calls per cap; cap8 median/p95 19.182/21.181ms, cap16 19.171/19.516ms, cap40 19.019/19.832ms. Timing shared CPU, excludes OCR/identity and does not qualify real pipeline target. Repeated candidate output checked deterministic. Frozen source manifest and blind review hash/individual raster SHA verified; three generated matching/projection tests passed. Run python -B -m unittest -v test_match; python -B audit.py. Source-safe package includes only code/tests, protocol hashes and aggregate counts. No source images, source rows, predictions, model weights or new labels.
