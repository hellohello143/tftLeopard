# 1024-to-640 editorial HUD diagnostic (no default promotion)

Four distinct publisher-resized 1024×576 prelaunch Set 19 stills were manually
read on their delivered rasters. They are from one conservative creator family;
actual original capture dimensions, session, patch and independent grouping
are unverified. No training, redistribution or qualifying evaluation permission
is asserted. Pixels and detailed references remain private.

Before any inference, one manual agent froze a source-hash-bound review of
stage, own bottom HUD level/gold, visible shop cards and coarse unit bodies,
alongside visible icon groups and literal tooltips. Level indicators beside
tacticians are separate evidence and do not substitute for hidden bottom-HUD
level. Labels and ROIs were frozen in delivered-raster pixels; no guessed body
identity was admitted. There are 9 readable primary HUD fields, 3 hidden,
12 occupied shop name/price pairs, 2 visible empty shop slots, 1 partial shop
slot, 38 coarse visible body regions and 3 partial body references. These
body/slot refs are not exhaustive truth or identity ground truth.

Delivered pixels were deliberately transformed to 640×360: RGB, Pillow 13.0.0,
exact Lanczos resizing, no manual crop. On this raster the same rater visually
confirmed the original nine visible primary HUD labels remain readable and all
three hidden remain hidden. Transformed RGB and mapped ROI evidence were
frozen before model outputs were produced.

| Route | Exact visible | Visible abstentions | Wrong | Hidden withheld |
|---|---:|---:|---:|---:|
| Unchanged original high-quality route, minimum 1280×720 | 0/9 | 9 | 0 | 3/3 |
| Explicit opt-in resized 640×360 route, unchanged lowres V3.2 exact | 6/9 | 3 | 0 | 3/3 |

The first row is a route refusal (4/4), not tested OCR capability at 1024.
The second row is not native and does not validate another source family.
Stage 2/4, level 1/2, gold 3/3 were exact; three visible abstentions remain
misses. Four calls on predecoded transformed frames were candidate-only,
median 45.235 ms, max 59.820 ms. One call per frame, not a warmed representative
latency benchmark; timings exclude decoding/resizing. No 95%/100 ms
qualification, no shop/geometry/identity model attempted, no accepted game
state, no default change. Shop/body/item labels are **not scored** by this
HUD-only diagnostic.

## Reproduce privately
Run from repository root with an approved local source manifest, raster root,
and separately frozen private truth files. Source pins are checked before
inference; existing private geometry/panel profile and OCR graph checks remain
in the existing loaders. The graph is PP-OCRv6 tiny, SHA-256 pinned by its
Reader. No model or raw source is in this package. The predict process creates
its output only once and does not open manual truth; a separate score process
verifies source membership, label digest and transformed RGB/visibility binding
and reports only aggregate counts. Re-score existing predictions without
repeating inference.

```sh
python tft-vnext-train/modern-hud-qa/editorial-resize-diagnostic/replay.py predict \
 --source-manifest /approved/private/source.json --image-root /approved/private/rasters \
 --output /approved/private/predictions.json
python tft-vnext-train/modern-hud-qa/editorial-resize-diagnostic/replay.py score \
 --predictions /approved/private/predictions.json --raw-truth /approved/private/truth.json \
 --transform-truth /approved/private/transform-truth.json --output ./aggregate-new.json
```

Generated tests cover abstentions, typed wrong values, hidden false candidates,
unsupported output and safe source containment. No real data or model replay.
