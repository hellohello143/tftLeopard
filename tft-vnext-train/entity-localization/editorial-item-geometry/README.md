# Unchanged item-square proposal baseline on four disclosed editorial stills

The four actual PC-layout Set19 prelaunch stills (publisher date 2026-11-21, one conservative creator-family, exact patch/capture-native resolution not certified) had already been used for other development diagnostics but are new by exact raster hash versus the prior 18-frame item-shape audit. Existing frozen manual group counts drove a **new raw-pixel manual per-square review before any item predictions**. The 32 marked visible approximate squares comprise 29 world-adjacent and 3 detail-panel squares; 6 further partial square positions were reviewed separately. No confirmed item identity, holder, equipment state or exhaustive item inventory. A detail-panel icon is not proof of a deployed item. Neither the panel nor adjacent body group has a directly printed item name tied to each square. The distinction between world and panel is location context, not verified player ownership.

| Candidate cap | Actual proposals | IoU≥.50 visible | Center within 6px | World IoU / center | Panel IoU / center |
|---|---:|---:|---:|---:|---:|
| 16 | 64 | 5/32 | 14/32 | 5/29 / 14/29 | 0/3 / 0/3 |
| 32 | 128 | 6/32 | 22/32 | 6/29 / 21/29 | 0/3 / 1/3 |
| 64 | 256 | 11/32 | 30/32 | 11/29 / 29/29 | 0/3 / 1/3 |
| 128 | 512 | 11/32 | 30/32 | 11/29 / 29/29 | 0/3 / 1/3 |

Separate maximum-cardinality IoU and center matches, including separate subset rematches. Partial sensitivity cap64 geometry IoU 0/6, center 3/6; cap128 IoU 1/6, center 5/6. These partial boxes are only approximate locations; they are not completed icons. Visible + partial matches are not an equipment score. Cap64 had 245 unmatched proposals by IoU, unknown not known false positives. No precision can be established. Internal model sizing/ranking/NMS unchanged and deterministic prefix checks pass.

**Actionable:** the proposal route ought to retain centers and resolve square size, not simply double the budget. At cap64 all 29 selected world icon centers have a matching proposal within radius 6px, but only 11 sufficiently overlapping boxes. Additional budget provided zero further visible matches. Detail-panel icons are too large for the world-square lattice; the current 704px-normalized shapes top out at 16px sides, about 23–24px on this screenshot, whereas the manually reviewed panel slots occupy much larger squares. Full overlap of a small proposal inside a panel square is still insufficient for IoU≥.50. A separately gated panel-slot route is warranted, rather than treating panel scopes as deployed equipment.

12 warmed in-memory model calls per cap, excluding source decode and identity/HUD: cap64 median 126.71ms, p95 242.18ms on shared CPU. Not fast enough as measured, not an end-to-end benchmark. Three contract tests pass. No identity baseline run without semantic ground truth. No model training, promotion or default changes.

Private replay: python -B audit.py. Tests: python -B -m unittest -v test_audit. Only the allowlisted source/test/aggregate/document files may be shared, not raw media, coordinates, frame inputs or predictions.
