# Slot visibility gate: lowers generated false assertions at too much cost

This is a separate, original-generated-only item-state training experiment,
motivated by the previous chroma adaptation's unknown-state failure. Two
64-tree classifiers actually fitted the same 6,424 augmented training slots
from 360 scenes using the same 115 features. The validity classifier learns
a binary target (visible empty/occupied versus unknown); original three-way
state output, frozen box regressor and .45 multiclass cutoff stay distinct.
The learned gate adds 64 trees but no training examples. The simple scalar
guard scores 1 - augmented classifier's P(unknown). Both only withhold.

Six fresh calibration groups (108 scenes, 1,895 slots) were used before
holdout scoring. Both independently selected .70 from the preregistered grid
to maximize correct visible counts under the requirement that each
calibration group's false unknown→empty and unknown→occupied counts be no
worse than original frozen. The scalar had 1,404 correctly visible slots
and 29/9 false unknown→empty/occupied counts on calibration; binary had
1,328 correctly visible and 21/6 false counts. No holdout threshold selection.

## New held-out generated results

Each entry is **visible correct / visible total; unknown→empty / unknown→occupied**.
Unknown denominators are 160 for each independent-renderer condition,
48 legacy normal, 116 legacy shifted. All three independent-renderer
conditions are paired views of the same 40 newly generated scenes;
do not count them as 120 independent scenes. No previous holdout reused.

| Condition | Frozen | Augmented | Scalar guard | Learned validity gate |
|---|---|---|---|---|
| New independent color | 265/320; 4/8 | 271/320; 3/11 | 196/320; 2/4 | 174/320; 2/3 |
| New independent low-chroma | 240/320; 23/11 | 272/320; 15/15 | 199/320; 6/7 | 163/320; 5/3 |
| New independent gray | 239/320; 27/10 | 265/320; 19/18 | 195/320; 9/8 | 158/320; 6/5 |
| Fresh legacy color | 380/385; 5/1 | 380/385; 4/2 | 376/385; 3/1 | 369/385; 3/1 |
| Fresh legacy shifted color | 293/318; 8/6 | 289/318; 8/7 | 258/318; 4/1 | 237/318; 3/1 |

See AGGREGATE.json for exact confusion, macro-F1, correct visible + box
IoU≥.50 joint counts, and timings. New-renderer joint counts equal its
visible-correct counts; shifted legacy joint correct 281/318 frozen,
278 augmented, 249 scalar, 229 learned. Full hint-prediction learned
p50/p95 ~52/62 ms (independent normal), 53/72 ms (low-chroma),
53/74 ms (gray), 65/82 ms (legacy shifted); shared CPU diagnostics only,
not full-screen extraction or a real-game latency benchmark.

**HOLD all alternate models.** Both guards reduced both false unknown cells
relative to frozen in this holdout (some equal, not strictly improved).
The separate gate provides a different safety/coverage tradeoff but
sacrifices more correctly recognized visible slots than the scalar,
adds inference cost, and fails the preregistered normal-color recall
preservation criterion. Ungated augmentation also fails unknown safety and
shifted-color recall. No model change or threshold promotion.
Do not tune against these locked results; another experiment needs new
independently generated holdout or genuinely authorized independently labeled
current gameplay evidence.

## Local rerun (exact original baseline required)

With NumPy/scikit-learn/Pillow and matching source plus original numeric-only
item model in an authorized local workspace, use a new output filename.
The public source checkout does **not** include the required original
weight artifact. Do not substitute weights or fetch data for this
experiment; skip rerun if missing. From repository root:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B \
  tft-vnext-train/item-localization/item-validity-gate/experiment.py \
  --item-source tft-vnext-train/item-localization --out /tmp/item-validity-rerun.json
```

Exact original dependencies are pinned and checked. No pictures, real
labels, private rows, fitted weights or per-case predictions included.
The scores are generator truth diagnostics only, not verified occupancy,
ownership, identity, modern Set 19 accuracy, or qualification for the
1,000-image benchmark.
