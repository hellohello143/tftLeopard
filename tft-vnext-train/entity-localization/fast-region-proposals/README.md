# Full-board geometry diagnostics

This research lane proposes **regions**, not champion identities, item identities
or board occupancy. It has an optional portable C accelerator for the unchanged
marker classifier and a source-bound interface for downstream hex mapping.

## Run a local still

From this directory in the complete repository (Python 3.12, PIL, NumPy, SciPy
and the existing marker dependency set):

```sh
python -m unittest -v test_region_contract
python frame_candidates.py /path/to/your-board.png
```

For the optional native CPU backend, compile the original source yourself.
The Python default is unchanged; no downloaded shared library is required.

```sh
cc -std=c11 -O3 -fPIC -shared region_stats.c -o region_stats.so -lm
python frame_candidates.py /path/to/your-board.png --trusted-native-library ./region_stats.so
```

The native path replaces only rectangular region statistics. The tested
environment used Linux and GCC; other platforms need their own build and
parity check. Inputs over 2.5 million pixels fall back to the prior region
implementation. The frame CLI returns source SHA-256, raster size, half-open
pixel boxes and **tentative** bottom-center points. A box-derived footpoint
is not a verified physical contact or cell. Uncertainty radii are heuristics,
not calibrated error bounds. Never infer bench, cell or item ownership from
these hints alone.

## Tested outcomes

- **Native statistics** ([audit](public/native-parity-aggregate.json)):
  exact feature matrices and full candidate dictionaries on 31/31 distinct
  private stills, 2,965 intermediate markers, 230 output proposals. Another
  1,245 synthetic edge-case regions matched. On 18 full boards the median /
  p95 decoded-to-proposal time fell from 116.9 / 198.0 ms to 75.9 / 105.8 ms.
  The four fresh-source boards went from 111.9 / 240.8 to 74.4 / 155.4 ms.
  The Penguin five had a lower median but slightly higher p95 (82.5 to 89.7
  ms). These measurements are not full HUD, identity, or game-state latency.
- **Fast contrast/bar experiment** ([audit](public/aggregate.json)): top 24
  regions found 35 of 221 reviewed bodies vs 30 for the prior marker on
  eighteen development frames. The increase came with 397 unmatched
  proposals vs 125 and lower reference-relative F1. This method also
  underperformed the prior marker on both other source cohorts. Not promoted.
- **Item-like squares** ([audit](public/item-aggregate.json)): on the eighteen
  development boards top 16 found 16 of 167 reviewed regions; top 64 found
  34 with 1,118 unmatched. No item or holder identification. Not promoted.
- **Synthetic-only second-stage verifier** ([calibration](public/proxy-calibration.json),
  [source-disjoint result](public/cascade-aggregate.json)): fit 6,079 proxy
  boxes from 60 original procedural scenes, with separate 15-scene calibration
  and test sets. Four additional creator/video groups with 34 newly annotated
  body regions were frozen before model scoring. The cascade retained both
  of the two matched regions and rejected six unmatched proposals, but added
  latency; 32 of 34 references were still missed. On the prior eighteen boards
  it removed 23 unmatched proposals at the cost of one match. Not promoted.

All matching uses one-to-one IoU at least 0.5. References are incomplete
single- or multi-agent manual reviews; an unmatched proposal is not necessarily
a false positive. Static preview publication dates and broadcast graphics do
not prove exact capture date, patch, or match independence. These benchmarks
do not establish representative production accuracy.

The public package includes original code, this document and aggregate
metrics. Real media, per-frame annotations, locally compiled libraries, and
model checkpoint files are omitted. Private benchmark entry points require
the appropriate pre-existing local inputs; ordinary users can run the CLI
and regression tests without them. The verifier can be recreated with
`calibrate_verifier.py` using this repository's procedural generator.
