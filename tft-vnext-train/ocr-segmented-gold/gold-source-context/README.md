# Observed source context helps only when it supplies information

Two matched 48-tree binary eligibility classifiers actually fitted the same
5,000 new generated source panels, one using 60 crop features, one 108
including actual observed left/right source bands and width support.
Depth12/leaf3/balanced, fixed .90 threshold, no threshold tuning. A fresh
600-scene calibration diagnostic and two independently rendered heldout
font/renderer groups were fixed in advance. Compare crop-edge and observed
finite-band envelope rules. Actual original segmented gold predictor and
its all-withhold defaults were not rerun or changed. This tests crop
eligibility, not OCR literal accuracy.

The training panels include 2,495 complete targets (1,124 clean, 846 unrelated
neighbor, 525 complete at frame edge), and 2,505 incomplete (1,014 visible
near extension, 241 far extension, 592 hidden at frame edge, 311 edge-cut,
244 covered, 103 blank). Actual neighboring pixels may contain an unrelated
glyph-shaped decoration; semantics of belonging to the token are generator
truth, never input metadata. The candidate envelope uses genuinely captured
margin width, not a ground-truth token extent or oracle support flag.
No outside-frame padding treated as evidence.

## Generated controls

Cells are complete coverage / complete total, then wrong incomplete
acceptance / incomplete total.

| Heldout | Crop rule | Observed-band rule | Crop classifier | Context classifier |
|---|---|---|---|---|
| Normal | 392/392; 344/408 | 209/392; 73/408 | 0/392; 0/408 | 65/392; 0/408 |
| Compact | 397/397; 327/403 | 205/397; 69/403 | 0/397; 0/403 | 52/397; 0/403 |

Diagnostic calibration (not used to tune): context head 50/282 complete
coverage versus crop head 0/282, both 0/318 false. Heldout context head's
accepted complete cases were exclusively the unrelated-neighbor category
(65/143 normal, 52/131 compact), not clean or frame-edge complete tokens.
The context head's limited accepted scope reflects this generator, not
semantic recognition of decoration versus extension. Finite-band rule
still falsely accepts far extensions (34 normal, 39 compact) and
interior covers (39 normal, 30 compact). Complete abstentions are 327/392
normal and 345/397 compact for the learned context head.
See aggregate for all per-kind counts and latencies. P95 normal/compact
(ms) crop classifier 5.96/6.07, context classifier 6.56/6.63, observed-band
rule 2.28/2.02 including observed context features. Shared CPU eligibility
diagnostics only, not full-game OCR.

## Exact-crop source quartets

160 freshly generated quartets, all four members share exact ROI pixels
within each quartet. On the wide source pair, the complete prefix crop
has blank genuinely captured adjacent context; its twin has a drawn
extension glyph just beyond the ROI but inside the captured image.
The source canvases differ and the ROI bytes match in all 160 pairs.
The crop rule accepts both in 160/160; the finite-band source envelope
correctly accepts complete and rejects visible extension in 160/160.
Both learned classifiers abstain both in this specialized pair subset.
This shows that neighboring *observed* pixels can add information, not
that any observed glyph necessarily belongs to a token.

The other two members are exactly the same captured canvas terminating
at the ROI edge: a complete token versus conceptual source continuing
beyond the actual captured frame. All 160 actual source images, ROI and
aspect pairs identical, and each arm gives identical pair scores and
decisions. Crop-only rule accepts both all 160, while source-band rule
and both learned classifiers abstain on both. No image processing can
recover unobserved source extent or establish hidden token absence from
identical captured inputs. These are correlated abstract constructions,
not evidence of exact real TFT equivalence frequency or actual HUD
renderer spacing.

**HOLD** both learned and deterministic alternate gates as production
completeness mechanisms. New context is useful for rejecting observed
neighboring ink, but finite context, unrelated decoration and interior
occlusion leave ambiguity. Do not tune on this heldout. Reliable verified
full-token origin/extent and source-specific evidence remain necessary;
no actual gameplay access, model accuracy, current Set19 qualification or
hidden digit inference here.

## Reproduction

Local pinned DejaVu/Liberation/Noto/OSI fonts, Python with NumPy, Pillow
and scikit-learn only. No network, real source, original OCR model,
training weights, generated images or raw assets needed/provided. Font
files must match declared local SHA-256; skip if absent. Actual OCR default
not run or modified by this experiment. From repo root with a new
report pathname:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B \
  tft-vnext-train/ocr-segmented-gold/gold-source-context/experiment.py \
  --out /tmp/gold-source-context-rerun.json
```

Source/plan and aggregate-only counts and timings; no images, fonts,
weights, per-case labels or literal predictions published. Real-current
footage and independent human label access remain unavailable.
