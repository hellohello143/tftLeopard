# Whole-token visibility is not identifiable from every crop

This generated-only experiment distinguishes obvious visible clipping and
occlusion from an entirely unobserved hidden extension. Two balanced
48-tree binary classifiers actually fit the same 5,000 fresh generated
panels (2,518 complete, 1,232 edge-cut, 757 occluded, 493 no-token).
Matched 12 edge/size/run vs 60 features including projection profiles,
depth12/minimum leaf3, fixed .90 threshold; no threshold tuning. A
600-case fresh diagnostic calibration set and two independently rendered
heldout font/renderer conditions have disjoint seeds. Compare a simple
edge-support rule, each learned gate, and exact original segmented OCR
*raw* diagnostic. The original actual default and strict gates both remain
1.01 (all-withhold).

## Observable separable controls

| Generated condition | Rule complete covered / incomplete false | Small learned | Profile learned |
|---|---|---|---|
| Calibration | 282/282; 104/318 | 203/282; 1/318 | 229/282; 2/318 |
| Heldout normal | 392/392; 102/408 | 62/392; 0/408 | 80/392; 0/408 |
| Heldout compact | 406/406; 119/394 | 23/406; 0/394 | 42/406; 0/394 |

All incomplete cases have generator-truth edge cut, cover or no token.
Edge rule falsely accepts covered cases even though the ink margins look
good. Both learned heads withheld all incomplete heldout controls, but
profile head also abstained on 312/392 normal and 364/406 compact complete
cases. The calibration false errors remain reported; no theoretical
guarantee. P95 eligibility prediction normal/compact: edge rule 1.14/1.03
ms, small 6.06/5.04 ms, rich profile 5.50/4.33 ms. Shared CPU diagnostic,
not full-frame OCR.

## Exact-equivalent counterexamples

We then constructed 240 new paired cases, each with a different crop hash:

* Complete-source short token with padding.
* A longer source composition with an actual generated digit appended
  entirely outside that exact crop.

The code copies the prefix unchanged, appends an actual nonblank glyph in
the extended source, crops to the original bounds, asserts identical raw
pixels and SHA for each pair, and supplies matching aspect and unknown
source extent to both. This is an abstract counterexample construction,
not evidence that exact equivalences occur in actual TFT HUD captures
or that this artificial spacing matches a real HUD.

| Identical-input comparison | Complete eligible of 240 | Incomplete false of 240 | Equal decisions and scores |
|---|---:|---:|---:|
| Edge-support rule | 240 | 240 | 240 |
| Small learned head | 20 | 20 | 240 |
| Profile learned head | 31 | 31 | 240 |

Frozen *raw* projection decoded the correct short literal for 240/240
complete crops, and asserted a raw literal for all 240 incomplete twins
(the identical literal each time). That apparent short reading is **not**
evidence of source-token completeness. Actual frozen default remains
zero accepted. No hidden digit is inferred. Pair members are dependent
synthetic counterexamples, not independent cases.

For these exact-identical pixel and known-metadata pairs any deterministic
pixel-only classifier necessarily has the same output on both. Accepting
a complete member means falsely certifying its incomplete twin; a zero
false requirement implies zero coverage on this ambiguous subset. A
policy requiring independently verified full-token source extent abstains
on all 480 unknown-extent pair members, accepting zero and falsely
asserting zero. This is a conservative policy, **not** an oracle supplying
the true hidden label.

## Decision and reproducibility

**HOLD** the learned gates. Keep explicit independent source extent
requirements and actual frozen all-withhold behavior. A new real source
capture/layout or independently verified full token region is necessary
to establish that hidden extension is absent; more threshold tuning on
these identical inputs cannot create information. Do not tune on heldout.

The packet includes original source, plan, aggregate counters/timings
only; no images, font files, model weights, per-example identities,
real clips or game labels. Requires NumPy, SciPy, Pillow, scikit-learn,
exact local authorized original numeric-only segmented model and pinned
local fonts. Original weight artifact absent from public checkout; skip
if unavailable and do not substitute. No public clean-checkout training
or modern game accuracy claim.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B \
  tft-vnext-train/ocr-segmented-gold/gold-eligibility-identifiability/experiment.py \
  --train-root tft-vnext-train --out /tmp/gold-eligibility-rerun.json
```
