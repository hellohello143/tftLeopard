# Learned glyph count: experimental segmentation recovery, not promoted

The frozen shared-glyph gold candidate's segmentation refuses unstable
projection runs. Its original default **and strict thresholds are 1.01**
(all-withhold), due insufficient prior synthetic calibration. That behavior
is preserved. A raw count-constrained rescue tests only the unstable-run
abstention; it never bypasses edge/contrast/unsupported geometry and still
requires the entire bounded pixel crop. This is a complete-token crop
experiment, not localization, visibility certification or production OCR.

Two matched 48-tree balanced ExtraTrees models were actually trained on
5,000 generated literal panels each (same rows, class invalid=1,431,
character counts 1..5=841/894/910/432/492, depth12, leaf3). One uses 12
size/run stats, the other 80 including projection profiles. Both reuse the
exact original frozen glyph MLP and full-token grammar. Raw rescue requires
glyph probability product≥.8 and a bounded valley-cut split covering all
ink; the independent calibration selects count-confidence threshold only.
Neither the glyph model nor actual default is retrained or promoted.

Fresh 1,200 original-generator stress calibration: small head raw rescue
63 exact, 4 wrong-visible, 2 invalid false; no feasible calibration guard
(1.01). Profile raw rescue 77 exact, 1 wrong-visible, 0 invalid false;
profile gate selects .60 and accepts 63 exact, 0 wrong/invalid. Thus the
predeclared finite empirical calibration passes, but is not a general
precision guarantee.

## Newly held-out independent per-character renderer

Noto/OSI fonts separate from training, independent placement/rendering,
fresh seeds, malformed and clipped/occluded negative cases. 800 panels
each normal and compact, true literal exact by construction.

| Scope | Visible exact | Wrong visible (shortened 4-digit subset) | Invalid/hidden false |
|---|---:|---:|---:|
| Normal raw frozen projection | 586/593 | 1 (0) | 58/207 |
| Normal rescue (either) | 0 added | 0 | 0 added |
| Compact raw frozen projection | 194/582 | 116 (26) | 52/218 |
| Compact small raw rescue only | 34 added | 14 (5) | 4 added |
| Compact profile raw rescue only | 39 added | 7 (1) | 4 added |
| Compact profile calibrated rescue only | 14 added | 0 (0) | 1 added |

The raw combined routes preserve baseline raw outputs and are exploratory
diagnostics, **not accepted values**. Compact raw profile combined gives
233/582 exact but 123 wrong-visible and 56 invalid false. The actual
frozen deployment still yields zero accepted on all these cases.
Count classifier total exact classes compact 305→372/800 (small→profile).
Profile's calibrated rescue recovers 14 compact exact strings but falsely
asserts one invalid/hidden string in the new holdout, despite zero on
calibration. This fails the zero-error gate objective. Normal holdout
has only 12 unstable runs, compact has 188; no normal rescue benefit.

Hint-crop pipeline p95 ~2.67→27.40 ms compact (raw projection vs
conditional profile rescue; includes count-model sklearn overhead),
4.36→4.62 ms normal. Shared-host diagnostic only. Count-class accuracy
is measured separately for every panel; runtime score prices the
conditional count stage only when unstable segmentation occurs.

**HOLD.** Retain all-withhold frozen default; no threshold/model promotion.
Do not tune on these held-out outcomes. No actual game label, current Set 19
visibility/recognition, canonical identity, or 1,000-image qualification.

## Reproduction limits

Requires exact original authorized local sources/weights, pinned local
DejaVu/Liberation/Noto/OSI fonts, NumPy, Pillow, SciPy, scikit-learn. The
original numeric model is not included in this source-only experiment and
is absent from the public source checkout; skip rerun if unavailable.
No network, real media or replacement model needed/authorized by this
protocol. From repo root with new output path:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B \
  tft-vnext-train/ocr-segmented-gold/gold-count-segmentation/experiment.py \
  --train-root tft-vnext-train --out /tmp/gold-count-rerun.json
```

Exact dependencies and fonts checked by SHA-256. Source/protocol and
aggregate observations only; no fonts, actual game assets, generated
images, per-case outputs, fitted weights or real gameplay.
