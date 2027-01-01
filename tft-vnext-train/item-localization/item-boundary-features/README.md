# Boundary/cover features: no consistent incremental recognition gain

A new 40-feature geometry ablation tests whether explicit rough-hint perimeter
and interior luma-gradient strength, consistency, support and offsets help
a learned item-slot classifier distinguish uncertain coverage from visible
slots. It reads only pixels and approximate hint boxes. There is no true
slot geometry, visibility mask, cover location, label or actual game asset
in the prediction features. Both actual 64-tree refits use the same 6,424
original generated chroma-augmented slots, 360 scenes, matched tree settings:
115 original features vs 155 including boundary evidence. The original
frozen baseline is a third reference. The .45 cutoff and regressor (original
115-feature prefix only) remain frozen. Fresh calibration cases are reported
only; no threshold or candidate decisions were selected there.

The independent holdout is a new procedural two-slot tray/bevel renderer,
with original symbols and balanced construction truth (320 visible and 160
unknown per color condition). Unknowns include 80 partial edge covers and
80 opaque central covers leaving perimeters largely intact. These are three
paired chroma versions of the same 40 generated scenes, not 120 independent
scenes. Two separate fresh original-family color groups test regression.

| Condition | Frozen visible correct; unknown→empty/occupied | Matched 115-feature | Boundary 155-feature |
|---|---|---|---|
| Independent color | 268/320; 2/0 | 273/320; 1/0 | 274/320; 2/0 |
| Independent low-chroma | 242/320; 6/0 | 275/320; 3/0 | 268/320; 4/0 |
| Independent grayscale | 239/320; 13/0 | 271/320; 4/1 | 267/320; 10/0 |
| Legacy fresh color | 345/346; 4/4 | 345/346; 5/4 | 345/346; 4/3 |
| Legacy fresh shifted color | 346/363; 7/7 | 346/363; 6/12 | 349/363; 5/13 |

Unknown denominators: 160 each independent condition, 47 fresh color,
125 fresh shifted. For independent gray, added features reduced the matched
model's unknown→occupied 1 to 0, but raised unknown→empty 4 to 10
(edge cover 2→4, center cover 2→6). Macro F1 of new boundary versus matched
refit: .8997 versus .8999 normal, .8825 versus .9006 low chroma, .8698 versus
.8889 gray. Correct-visible + box IoU≥.50 counts equal visible-correct counts
in this independent renderer; shifted original joint counts 339/340/342 for
frozen/matched/boundary. Boundary adds processing cost (new independent p95
57/58/58 ms versus matched 44/49/48 ms; shifted original 89 ms versus 73 ms).
These are noisy shared CPU, hint-conditioned complete candidate prediction
times, not full-screen game latency.

**HOLD.** Boundary features do not consistently improve matched capacity
on independent generated styles, raise normal-shift false occupied
assertions relative to frozen (7→13), and increase inference time. The
ungated augmented comparator also fails normal-shift unknown-safety
(7→12). No defaults, thresholds or weights changed. Do not tune on these
new held-out results.

## Local reproducibility

Exact original baseline sources and numeric-only weight hash are mandatory.
The public source checkout omits the original local weight artifact; do not
substitute or fetch it for this experiment. With a matching authorized local
workspace, NumPy/scikit-learn/Pillow, and the original model present, execute
from repository root with a new output path:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B \
  tft-vnext-train/item-localization/item-boundary-features/experiment.py \
  --item-source tft-vnext-train/item-localization --out /tmp/item-boundary-rerun.json
```

The packet contains preregistered source, aggregate counts and documentation
only. No pictures, model artifacts, actual game labels, per-example data,
canonical identities or claims of live/current Set 19 accuracy. No benchmark
qualification or 1,000-image gate reached.
