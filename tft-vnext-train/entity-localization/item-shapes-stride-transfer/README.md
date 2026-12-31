# Exact item-shape stride replication and opt-in gate

45 additional previously retained Set19 development previews with source-only manifests and exact unique hashes: 22×640×360, 22×1280×720, one 2560×1440. Exact hash-disjoint from prior22; explicit same-scene upgrades excluded. 45 group keys across 30 acquisition folders, not independent games. No new media, labels, capture-patch certification or recognition accuracy. The optional dispatcher only enables the frozen exact stride implementation on verified RGB sizes 640×360,1024×576,1280×720,2560×1440. Default, other modes and dimensions retain the existing baseline/validation behavior. No production promotion.

Bitwise parity: 1,620 rectangle planes / 66,653,280 float64 values, 270 score maps and local maxima, 24,840 ordered top indices. All 270 serialized payloads at caps 0,1,16,32,64,128 identical (10,845 candidate rows); all timed cap64 calls also matched. Three dispatcher/fallback contract tests pass.

| Timing cohort | Baseline p50 / p95 ms | Stride p50 / p95 ms |
|---|---:|---:|
| All first-frame, 45 calls | 154.460 / 221.593 | 107.081 / 192.827 |
| All warmed, 135 calls | 147.452 / 236.323 | 109.242 / 182.115 |
| 640 warmed, 66 calls | 134.999 / 231.582 | 100.019 / 169.865 |
| 1280 warmed, 66 calls | 158.377 / 234.682 | 114.532 / 173.732 |
| 2560 warmed, 3 calls, one image | 192.700 / 234.828 | 152.111 / 234.161 |

Fresh Python process and fixed single-thread BLAS/OMP/MKL; complete file open/read/decode + shape score/rank/NMS/payload, AB/BA interleaved. First frame is not OS-cold (source bytes prehashed and imports done).

Fixed separate 45-source AB/BA plus matched baseline A/A noise control, all exact payloads. CPU total 6.507→4.522s (~30.5% lower), CPU p50/p95 141.088/191.424→98.481/125.837ms. Wall p50/p95 141.112/195.803→98.486/125.846ms. Stride faster in 45/45 CPU and wall pairs and all nine five-source blocks. Median pair CPU delta36.317ms. A/A abs wall jitter p50 21.083ms/p95 101.818ms; cgroup stats unavailable. No same-lane concurrent benchmark; shared system CPU not exclusive. Stable CPU improvement, noisy wall tail still above 100ms, no full pipeline qualification.

Standalone fresh shell Python memory workers, same 45-frame replay: prior peak 86,800 KiB, stride86,680 KiB; very similar. Pre-loop high-water49,364/49,372 KiB; single first model call226.498→110.223ms, illustrative only. Earlier Python subprocess peak99,348 KiB before and after both loops suggests inherited parent high-water, retained as limitation. Standalone memory control is more informative.

Remaining measured hotspot: three-dimension profile stride total368.364ms, NumPy ufunc reductions own111.449ms, cumsum45.524ms, PIL resize45.153ms. Next test exact per-channel max/directional edge prep, preserving float bits and output; no approximation/tuning. No qualification, default change or push.

Replay with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B transfer_benchmark.py; python -B cpu_noise.py. Separate shell process for each python -B transfer_benchmark.py --memory baseline / stride. Tests python -B -m unittest -v test_dispatch. Only explicitly allowlisted source, protocols and aggregate data; no private cohort/source rows, images or candidate predictions.
