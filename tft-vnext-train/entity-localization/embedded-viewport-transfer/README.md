# Embedded-display body geometry: actual preview-only diagnostic
Three newly sourced 1280 previews same creator, three VODs. Independent prior reviewers established approximate displayed game rectangle within embedded image, **not exact native game viewport**. Actual derived approximate width/height noninteger normalized scale. The strict previously frozen verified-viewport route abstains3/3 with unknown viewport and rejects approximate noninteger rectangle3/3. No bypass or calibration claim.

Separate source-preview-only approximate display crop diagnostic frozen before pixel review. Crop supplied approximate rectangle, resize unchanged ridge to 640×360, rational projection back to source preview pixels. Underlying game geometry not registered. Independent manual 42 selected plausible body boxes (30 clear,18 local bench), exact source/crop SHA frozen before model predictions, no identity labels; partial and drag display separated. One-to-one IoU≥.50 only against visible selected regions.

| Candidate path | Matches /42 | Proposals | Bench /18 | Timing p95 ms |
|---|---:|---:|---:|---:|
| Full preview top8 |6|24|2|187.5|
| Approximate displayed crop top8 |10|24|5|39.9|
| Full preview top16 |11|48|3|74.0|
| Approximate displayed crop top16 |14|48|7|46.8|

Candidate queue only, not true viewport mapping, calibrated positions, actual occupancy/identity. Highlighted drag-display matched only in approximate crop at both caps; actual settled deployment remains unknown. Timing file read/hash/decode/geometry/JSON from 9 postwarm calls/arm on shared CPU; unstable full-preview latency reflects contention, no general speed claim. No OCR or full game state. Same creator; not representative.

Two generated interface tests: invalid source rect and explicit unverified status. Run python -m unittest -v test_approx. Private replay uses independently authorized source geometry; original code and aggregate only, no photos/box rows/labels or underlying game media.
