# Portable one-pass palette candidate rank

Use NumPy/Pillow-only lightweight feature and rank primitives; runtime no ONNX or scikit-learn dependency, no dense experiment plan loading. Same frozen existing 40×40 letterbox/proportional crop and palette descriptor. Precompute allowed gallery class groups; score broad proposals only once, strict subset uses same score matrix. Exact deterministic class order, raw target similarity margins and local review ranking retain previous semantics. Requires valid source-bound external review/proposals and caller-owned reference gallery; no model training, no pixel/body identity acceptance.

Tested equivalence on previously used three Janelle/Shaunz development screenshots, two conservative creator groups, 35 native broad crops and 27 strict subset rows (62 total rank rows). All 35 square crops bit-identical, all 62 within-crop rank/order rows identical, all strict leaders identical, max absolute margin difference 0.0. Generated test fixture suite passed 3/3. Five interleaved timing repeats per source on one CPU thread; comparing combined strict+broad path old two-pass to new single-pass:

- Original p50 18.43 ms, p95 51.26 ms.
- Portable p50 10.90 ms, p95 30.28 ms.
- About 1.69× shorter p95, 40.9% lower observed combined latency, no output difference.

This is a same-source implementation equivalence and timing diagnostic, not fresh recognition or accuracy. Warm runtime excludes loading and source bytes, no automatic detection or canonical identity; source labels, derived reference descriptors and image bytes remain private. Future user-facing API should wrap this with exact source/crop SHA and reviewed unique literal query from the prior source contract.
