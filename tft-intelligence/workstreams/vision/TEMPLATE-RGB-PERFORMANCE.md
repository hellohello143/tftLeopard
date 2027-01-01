# Exact RGB template representation

32×32 RGB template arrays now use signed int16 instead of float64. Channel differences fit in [-255,255], and the mean still uses float64. Non-RGB modes retain the previous float conversion. No scoring threshold or template-cache limits change.

Generated parity: 1,296 RGB pair scores, 16 floating-mode controls, 50 cached/uncached field observations all matched exactly. At 128 RGB cached templates the array payload decreased from 3,145,728 to 786,432 bytes (75% reduction; not total process memory). Forty interleaved paired trials of 3,200 scores measured median 33.75→30.91 ms and p95 47.66→35.10 ms (34/40 wins); an independent rerun had median 29.61→28.53 ms and p95 41.71→36.75 ms (32/40 wins). This measures only generated template scoring, not complete game recognition or accuracy.
