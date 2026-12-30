# Optional exact native marker backend, v2

This CPU-only extension retains the frozen v2 marker model, features, proposal
threshold, and geometry. It computes color masks, row/column component shape
features, and local dark-stripe scans in portable C11. It reuses the first
native region-statistics implementation and leaves the default NumPy path
untouched.

## Build and run

From this directory on the tested Linux/GCC environment:

```sh
cc -std=c11 -O3 -fPIC -shared ../fast-region-proposals/region_stats.c -o region_stats.so -lm
cc -std=c11 -O3 -fPIC -shared marker_parts.c -o marker_parts.so -lm
python native_frame.py /path/to/board.png --region ./region_stats.so --parts ./marker_parts.so
```

Load only trusted libraries built locally from the sources. No public binary
or source media is shipped. The CLI emits the same source-pixel candidate
boxes and tentative feet as the previous backend. No hex assignment, health
amount, or identity is implied. Use the ordinary Python CLI on platforms
where you cannot compile and run the parity checks.

## [Parity and timing](public/parity.json)

All 110 numerical feature columns were bit-identical to NumPy for every
intermediate component on 37 distinct private stills (3,474 components).
Every final candidate dictionary matched exactly, including candidate scores:
262 proposals total. The 12 synthetic border/noise/strict-darkness fixtures
also matched across 3,283 components.

| Source group | Frames | NumPy median / p95 | Native v1 | Native v2 |
|---|---:|---:|---:|---:|
| Full-board development | 18 | 134 / 312 ms | 84 / 162 ms | 51 / 126 ms |
| Four source-disjoint test boards | 4 | 121 / 378 ms | 75 / 128 ms | 48 / 80 ms |
| Publisher playfield crops | 4 | 231 / 471 ms | 159 / 372 ms | 110 / 240 ms |
| Penguin guide screenshots | 5 | 59 / 147 ms | 42 / 51 ms | 25 / 70 ms |

Arms were alternated on a shared CPU, four warmed calls per frame/arm, and
include image decode and geometry, not model initialization, file hashing,
identity scoring or full HUD. Timing varies with runtime contention and
source; e.g. the small Penguin p95 was higher for v2 than v1. This release
improves speed, not recognition accuracy. The real-source benchmark runner
requires the previously frozen private input manifests. Tests on production
operating systems and independent hardware remain outstanding.
