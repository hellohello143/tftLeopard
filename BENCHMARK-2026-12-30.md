# v0.2 vision sprint — benchmark checkpoint (2026-12-30)

This is a development research release, not a trained current-patch gameplay system. Five original sequence OCR checkpoints were trained on 224,000 procedurally generated observations; no actual gameplay pixels were used in training. Other lanes trained original synthetic entity/localization, layout and temporal models. We also evaluated published PP-OCRv6 pretrained weights locally under documented terms, without external inference. The actual v0.1 evidence pipeline remains unchanged.

## Historical reference diagnostic (two sets of 12 stills)

Each set has 32 manually legible HUD values and four hidden fields. On the previously unused second set, two readers independently agreed 36/36 labels before inference. Exact source hashes are disjoint; match/creator independence and exact patch are unknown. This is not representative modern VOD accuracy. Prior-seen data was used for engineering diagnostics; fresh models and policies were frozen before scoring the fresh batch.

| Reader | Seen-development correct / wrong / abstained | Fresh-reference correct / wrong / abstained |
|---|---:|---:|
| Released v0.1 OCR | 2 / 0 / 30 | 2 / 1 / 29 |
| Prior tuned classical | 18 / 0 / 14 | 15 / 0 / 17 |
| Tiny-heavy trained OCR | 27 / 1 / 4 | 25 / 5 / 2 |
| Gold-agreement hybrid | 27 / 0 / 5 | 25 / 2 / 5 |
| PP-OCRv6 Tiny, synthetic gate .90 | 11 / 0 / 21 | 14 / 0 / 18 |
| PP-OCRv6 Medium, synthetic gate .50 | 24 / 0 / 8 | 25 / 0 / 7 |
| Tiny-trained + PP Tiny .90 union | 29 / 0 / 3 | 26 / 1 / 5 |
| Tiny-trained + PP Tiny .85 exploratory union | 30 / 0 / 2 | 27 / 0 / 5 |
| Tiny-trained + PP Medium .50 union | 31 / 0 / 1 | 27 / 0 / 5 |

All listed readers and unions withheld the four hidden fields in each small sample. The exploratory unions were not chosen using fresh truth, but prior development results influenced model exploration. On an independent 600-image generated stress, tiny + PP .90 union achieved 94.33% accepted precision with 7/136 hidden false accepts; it **fails** unattended-label trust gates. A stricter combination improves the precision/coverage tradeoff, still research-only. No accepted claims from any model automatically become verified gameplay facts.

## Other lanes and integration

- Historical class-agnostic learned-marker/heuristic-body hybrid improves source-label-relative box F1 0.384→0.458 on seen set and 0.391→0.484 on fresh set. Recall slightly decreases; no champion identity/occupancy claim. Pure neural regression failed historical transfer.
- Learned layout gates improve synthetic visibility and geometry; transfer to historical frames remains poor. Use reviewed, source-bound geometry only.
- Nonlinear temporal filter: simulated holdout accepted precision 97.96% normal, 95.82% mixed corruption, 94.20% novel severe; strict coverage 40.65%, 32.87%, 23.39%. Severe and event gates not met; no real-event claim.
- Local [runtime demo](tft-vnext-train/runtime-demo/README.md) and [temporal evidence bridge](tft-vnext-train/temporal-filter/integration/README.md) are candidate-only, rights-gated code and tests.
- Fast MLP OCR around 1 ms per preloaded crop; PP Tiny around 20–25 ms per crop; PP Medium roughly 0.5–0.6 s under shared CPU. These are not VOD throughput measurements.

The next milestone is a permission-cleared native-resolution completed-game capture and a larger match-independent gold set. No deployment or public raw media. See PUBLIC_RELEASE.md for package boundaries. Underlying game data and third-party models retain applicable terms.
