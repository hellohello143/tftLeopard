# Low-chroma item-state adaptation: promising generated gain, not promoted

Two same-size 64-tree ExtraTrees classifier fits were actually trained on
6,424 original generated slot examples from 360 training scenes (115
features; max depth 14; minimum leaf 3; balanced classes). The matched clean
retrain reproduced frozen classifier confusion counts across every evaluation
condition. The alternate fit changes only training chroma: 25% grayscale,
25% low-chroma, 50% unchanged. The original box regressor and .45 cutoff
are unchanged. Plan and source were fixed before execution; no holdout
threshold selection or further fit.

| Held-out generated condition | Slots | Macro F1 frozen → augmented | Visible state correctness | Unknown→visible errors |
|---|---:|---:|---:|---:|
| Independent renderer normal | 480 | .678 → .756 | 60.9% → 69.7% | 8 → 11 / 160 |
| Independent renderer low-chroma | 480 | .615 → .749 | 57.2% → 70.0% | 17 → 16 / 160 |
| Independent renderer grayscale | 480 | .607 → .752 | 57.8% → 71.3% | 25 → 20 / 160 |
| Fresh original-family normal | 459 | .966 → .958 | 99.3% → 99.0% | 5 → 6 / 50 |
| Fresh original-family shifted, normal color | 417 | .901 → .887 | 91.8% → 91.2% | 11 → 14 / 100 |

The independently written second procedural renderer uses new invented
geometry, ornamental strokes, layout, backgrounds and explicit cover labels.
Its three chroma conditions are paired transformations of the same 40 scenes,
not 120 independent scenes. No unknown→occupied or empty vs occupied tradeoff
is erased by the combined error count: `AGGREGATE.json` preserves the separate
confusion cells and actual counts, as well as exact visible-state + box IoU
joint recall. Generalized synthetic recognition improved, especially
monochrome, but did not meet the predeclared normal-color regression and
unknown-safety constraints. **HOLD the candidate; no default model/weight
change.** Do not tune on these held-out results. A future candidate and a
new independently frozen holdout would be necessary.

Example rerun from repo root, with NumPy/scikit-learn/Pillow and the exact
original numeric-only item model in an authorized local workspace. The
required weight artifact is not included in the public source checkout or
this packet; do not substitute weights, and skip execution if it is absent.
No network or footage is needed; report filename must be new:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B \
  tft-vnext-train/item-localization/item-chroma-model-control/experiment.py \
  --item-source tft-vnext-train/item-localization --out /tmp/item-chroma-rerun.json
```

The experiment hashes all four exact baseline dependencies; altered code or
weights are refused. CPU times measure complete hint-conditioned candidate
prediction on generated images, not full-frame gameplay, and are shared-host
diagnostics only. No actual TFT visual asset, real slot label, game clip,
trained candidate weight, image or per-case prediction is included. All
labels are generator truth; nothing here demonstrates current Set 19 item
recognition, verified occupancy/ownership, real-game accuracy, or the
1,000-image qualification gate.
