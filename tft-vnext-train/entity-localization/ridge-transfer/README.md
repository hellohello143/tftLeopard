# Confirmatory evaluation: where body localization fails
Eight 640×360 board previews, eight separate VOD files, **three creators entirely excluded from the earlier thumbnail-ridge studies**. All 69 selected body boxes, coarse visible rail-color class and approximate bar centers were frozen before inference. Source/reference rows and images are private and omitted. All eight preselected files retained.

| Experimental arm | Body matches / 69 | Emitted | Unmatched to selected refs | Decode-to-result p50 / p95 (ms) |
|---|---:|---:|---:|---:|
| Existing marker | 10 | 40 | 30 | 12.4 / 16.5 |
| Faster thin ridge top 8 | 24 | 64 | 40 | 14.4 / 16.0 |
| Faster thin ridge top 16 | 36 | 128 | 92 | 14.7 / 18.6 |

One-to-one **body** IoU ≥0.50; don't mislabel partial-reference ratios as game-state accuracy. At top 16, the detector found 42/44 green bar centers, 10/14 red and 5/9 weak/dark. No center expected for 2 rows with no visible bar. Only 27 of the 42 correctly found green centers projected to the right body at ≥0.50 IoU; 8/10 matched red centers and 0/5 weak centers projected correctly. In total 36 body matches, 35 of which also matched the same manually marked rail. Rail center tolerance ±9 px horizontally and ±3 vertically, independent one-to-one assignment. Geometry projection is now a measurable bottleneck; simply adding more green bars does not solve it. No unit IDs, occupied hexes, item holders, composition state or video frame rate inferred. All timings from 16 postwarm paired calls per arm; not comparable as absolute latency across different machines or loads.

Run `python -m unittest -v test_transfer` for one-to-one metric checks. `transfer.py` replays the private benchmark given the previously approved dependent modules, artifacts and original local references.
