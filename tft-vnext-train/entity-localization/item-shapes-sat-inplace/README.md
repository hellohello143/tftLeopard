# In-place padded integral allocation: exact but modest full-route benefit

The prior channel-gradient route creates a float64 integral plane by axis-0 cumsum then axis-1 cumsum and pads a zero border. This optional variant preallocates the final padded float64 output, initializes positive-zero border, sums axis0 into the inner view and sums axis1 in-place. Arithmetic order/dtypes identical; removes explicit temporary/padding allocation operations (not a measured peak-memory reduction). Unsupported plane layout/dtype and non-approved image modes/dimensions fall back to previous route. No interpolation/identity/model changes. Only explicit opt-in, default prior.

Screening on one representative per three retained dimensions: SAT 109.981/424.039ms cumulative profile (25.94%), passes materiality gate. Thirty interleaved paired calls of three SAT planes: CPU total580.740→370.423ms (-36.2%), p50 16.956→11.942ms, p95 35.264→19.502. Every raw plane bit-identical.

Full exact parity across 67 previously disclosed developer rasters: 56,256,885 SAT values including +0 borders, 99,239,328 rectangle values, 402 score planes, 36,984 stable top indices, 402 serialized payloads at six caps and 16,147 candidate rows identical. Additional timed cap64 outputs equal. Four generated tests (including opt-in/fallback) pass. No new recognition/accuracy.

| Full route, 45 fixed AB/BA pairs | Prior channel | In-place SAT |
|---|---:|---:|
| CPU total | 3.708 s | 3.340 s |
| CPU p50 / p95 ms | 76.591 / 123.248 | 71.385 / 130.406 |
| Wall p50 / p95 ms | 76.613 / 123.259 | 71.392 / 136.362 |

CPU and wall faster 35/45 pairs; all nine five-source median deltas positive. Fixed A/A wall abs jitter median12.13ms/p95 42.544ms versus paired wall median gain8.435ms. Reprofile on three dimension representatives SAT cumulative50.732→37.093ms. Full route includes decode and output, single-thread settings, shared CPU noise, no stacked cross-run speed extrapolation.

**Decision: retain optional source-only candidate; do not promote.** Full CPU savings modest (~9.9%) and p95 wall got worse in this run despite isolated SAT gain (shared-host tails noisy). No qualification. Avoid further SAT tuning. Remaining self-time profile cumsum36.027, resize34.793, rectangle grid33.197ms over three representatives; focus next on actual localization data rather than incremental micro-optimizations. No default or push.

Private replay python -B pilot.py, then python -B benchmark_sat.py with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1; tests python -B -m unittest -v test_sat test_gate. Share code/tests/aggregate only; no media, labels, raw maps or candidate rows.
