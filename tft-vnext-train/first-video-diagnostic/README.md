# Historical short video diagnostic, not a current-set score

A real silent PC TFT gameplay excerpt from the [Cloud Gaming Video Dataset (2020)](https://github.com/stootaghaj/Cloud-Gaming-Video-Dataset) provided the first end-to-end short-video diagnostic. The [publisher's copyright notice](https://drive.google.com/file/d/17dqofyMjlbqPcoS7O1a55ySdiPWjRx01/view?usp=sharing) explicitly lists Teamfight Tactics in its noncommercial gameplay dataset; see also [Riot legal policy](https://www.riotgames.com/en/legal). The exact [publisher file](https://drive.google.com/file/d/1dy_AVS1AT71zPnzkheaJQju4WhkhZGAL/view) is a 4 Mbps encoded rendition (not certified native game capture), 15,087,654 bytes, SHA-256 `06a52ef2c3ea46f10c78dda4df7993c3bd812a65538a55ae03c883f1d3eab569`. FFprobe found exactly one video-only H.264 stream, 1280x720, yuv420p, 30 fps, 902 frames, 30.066667s. No audio/music was retrieved. Whole-game completion, exact historical patch, modern HUD, and current-set applicability are unverified. No rights to train, redistribute, republish or qualify this clip are asserted. Original footage, extracted frames, source-specific manifest, reviewed rows, and per-frame predictions remain private.

Frozen research-only `native720_stage_track_v1_frozen.py` (SHA `5d5abc4f0ae85b2ad5ecd5ff03c63a9270a19d2a43b6defd56ea625f3809267c`), with existing V3.8 exact private locally pinned geometry profiles/reader weights, was run once on each of the 12 decoded native rendition samples at actual PTS 0 through 11 seconds. A single assistant inspected the complete rendered frames and magnified crop views and froze 36 visual references before inference; each readable reference binds the exact PTS, PNG and ROI RGB bytes. This is not dual-human independent adjudication. No smoothing or inferred temporal states. The 18 sampled subsequent seconds (12–29 inclusive) had no changes in the three reviewed HUD fields, so no additional accuracy denominator was added. This does not establish continuous absence of changes between samples. This is a single correlated historical clip with constant values, not 36 independent trials.

| Field | Correct / readable | Wrong emissions | Readable abstentions |
|---|---:|---:|---:|
| Stage | 0/12 | 0 | 12 |
| Level | 0/12 | 12 | 0 |
| Gold | 0/12 | 0 | 12 |

The model's current-layout level ROI consistently bound the wrong non-level token in this old HUD; the correct player level remains readable even in the one sample where the shop's XP control is hidden (separate visible own mascot badge). Hidden/unknown semantic-reference counts were both zero; there is no measurable hidden false-accept rate here. Neither current Set19 accuracy nor all-frame/game-state/unit identity accuracy was measured. The first twelve-frame prediction loop ran at 14.46 sampled decoded frames/s, p50 58.24 ms and warm p95 153.87 ms; sampling/PNG export + configure + loop 4.947s. The already-completed dense speed-only run requested 250 ms cadence: 45 actual sampled frames over the first 12s, final PTS 11.7333s due to real native sampling cadence, 17.58 decoded frames/s, warm p50 55.88 ms and p95 64.07 ms; sample export + configure + prediction 14.330s. It did not score or export field values and cannot support accuracy, live capability or source 30-fps throughput claims. The clip is only historical regression evidence. **Current 2026 footage is required next.**

## Reproduction

The package provides only harness, generated integrity test, and aggregate results, not source data or model artifacts. It runs from the original project directory layout against the existing locally available frozen reader/runtime and required verified private profiles and weights. The public source-only package cannot by itself reproduce private review evidence. Use the publisher's original permitted download/private local copy, independently verify source-specific permissions, create a pinned private manifest with the explicit noncommercial scope and source hash, then run these commands from this directory with local paths/digests. The predict process accepts a pre-frozen label digest but never loads the label file. Caller is responsible for real pre-prediction independent review; a digest alone does not prove chronology. Run each invocation in a new process; outputs refuse overwrite.

```sh
python video_hud_bench.py prepare --video CLIP.mp4 --source-manifest SOURCE.json --source-sha SHA --source-manifest-sha SHA --out SAMPLE_DIR --duration 12 --cadence-ms 1000
# Review native sample pixels and write private truth JSON, including per-field readable/hidden/unknown and exact ROI pin. Then freeze the truth hash.
python video_hud_bench.py predict --sample-dir SAMPLE_DIR --sample-sha SHA --model-sha SHA --truth-sha SHA --out PRED.json
python video_hud_bench.py score --sample-dir SAMPLE_DIR --sample-sha SHA --truth TRUTH.json --truth-sha SHA --predictions PRED.json --pred-sha SHA
python -m unittest -v test_video_hud_bench.py
```

Model manifest: `../../tft-public-footage/native-direct/NATIVE720-STAGE-TRACK-PUBLIC-FILES.json`. Entry hash checked before inference. The existing model itself verifies local geometry profile/panel-policy hashes; model artifact availability is not guaranteed by this source-only manifest. Throughput measures explicit sampled calls, not video decoding in real-time; weight seconds are intervals between selected native PTS and are descriptive approximations, not continuous truth.

See `PUBLIC-HISTORICAL-SHORT-VIDEO-AGGREGATE.json` and `PUBLIC-HISTORICAL-DENSE-THROUGHPUT.json` for measured aggregate details. The existing model is unchanged; no current-set model, training, validation/qualification or promotion claim is made.
