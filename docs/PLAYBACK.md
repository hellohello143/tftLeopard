# Reading the HUD during YouTube playback

**December 31, 2026 · Set 19 · Two creators · 89 playback samples**

Does a filter for pale numbers help when a coin icon or a dark panel sits next to the text? On the first recording it recovered six more correct fields in playback. On the second it lost four. Keep `hud_light` optional and test it per field on each new layout.

[Playback chart](../art/hud-playback.svg) · [Reader and scoring guide](../tft-intelligence/workstreams/vision/README.md#score-a-reviewed-replay) · [Benchmark requirements](BENCHMARKS.md)

## Playback results

Each sample covers stage, level and gold. A correct read must match the visible text exactly. A withheld readable field counts as a miss. Hidden fields have a separate denominator.

| Recording | Profile | Correct / readable | Wrong | Withheld | False accepts / hidden |
| --- | --- | ---: | ---: | ---: | ---: |
| [Send TFT](https://www.youtube.com/watch?v=lll25tmAb7s&t=104s) | Existing | 125 / 145 | 1 | 19 | 0 / 50 |
| Send TFT | Mixed | **131 / 145** | 0 | 14 | 0 / 50 |
| [shurkou](https://www.youtube.com/watch?v=0Eli_TQUzbo&t=152s) | Existing | **48 / 72** | 0 | 24 | No hidden fields |
| shurkou | Mixed | 44 / 72 | 0 | 28 | No hidden fields |

| Mixed profile | Stage | Level | Gold |
| --- | ---: | ---: | ---: |
| Send TFT | 65 / 65 | 30 / 40 | 36 / 40 |
| shurkou | 0 / 24 | 22 / 24 | 22 / 24 |

The stage reader used the same settings for both profiles. It withheld **every stage** on the second recording. The level and gold filter cannot fix that failure. Checking the stage crop and text contrast on unseen layouts is the next experiment.

## What was sampled

The test used muted browser playback of two completed matches. The first upload was published December 31 and described by the creator as patch 19.2. The second was published December 30. Upload dates do not establish capture dates or independently verify patches.

- **Send TFT** — Eight windows began at 104, 269, 603, 723, 1000, 1174, 1430 and 1820 seconds. They contributed 10, 5, 10, 5, 10, 5, 10 and 10 samples respectively.
- **shurkou** — Two windows covered approximately 2:32–2:43 and 15:05–15:16. Each contributed 12 samples. The windows contained only two distinct visible stage, level and gold combinations.

Sampling was approximately once per second. Three lossless crops came from each rendered 1920 × 1080 player view. Timing used the browser playback clock, with roughly 0.15 s tolerance, rather than native presentation timestamps. A single AI reviewer read the visible values before scoring OCR. No independent review was performed. Only the aggregate results are retained here.

## Repeating the comparison

The existing profile uses `hud` on all fields. The mixed profile keeps `hud` on stage and uses `hud_light` on level and gold. Both use English Tesseract 5.5.0 with a minimum score of 0.60. The manually selected boxes below use top-left pixel coordinates and exclusive right and bottom edges.

| Field | Box (left, top, right, bottom) | Accepted text |
| --- | --- | --- |
| Stage | `761, 4, 809, 31` | `[1-9]-[1-9]` |
| Level | `317, 882, 356, 908` | `(?:[1-9]\|10)` |
| Gold | `949, 883, 993, 911` | `[0-9]{1,3}` |

For a fresh evaluation, use an authorized local copy, review the screen regions, then label native timestamps before running either reader. Keep unknown, hidden and visible zero distinct. The local scorer requires exact timestamp pairs and the same source hash. Browser times alone cannot recreate the original pixels.

## Calibration history

Thirty separate paused views of the Send TFT recording between 1:50 and 33:10 informed filter design. Some playback windows are close to those views. **Exclude this source from a qualifying holdout.**

| Profile | Correct / readable | Wrong | Withheld | False accepts / hidden |
| --- | ---: | ---: | ---: | ---: |
| Native | 13 / 80 | — | — | — |
| Existing | 71 / 80 | 1 | 8 | 1 / 10 |
| Mixed | 79 / 80 | 0 | 1 | 0 / 10 |

Dashes indicate unreported counts. Calibration and playback results stay separate. Adjacent samples are correlated, the crop geometry is manual and the playback test did not time full-frame processing. Neither recording establishes full-match accuracy or real-time throughput. No media, training examples or individual labels are included.
