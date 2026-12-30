# Thin color ridges on thumbnail-scale boards
A small health-bar fill often survives 640×360 compression as just one colored scanline. This image-only candidate generator looks for horizontal local red/green color ridges, then projects a scale-bounded body box below each. No source-pixel training or template lookup. It does **not** identify a champion, whether a slot is occupied, who holds an item, or remaining health. Run only when upstream evidence confirms a board, not when a carousel or other scene is visible.

| 640×360 sources | Prior matches/proposals | Ridge top 8 | Ridge top 16 |
|---|---:|---:|---:|
| Three fresh combat VODs, 25 selected bodies | 2/15 | 7/24 | 9/48 |
| Prior three Twitch boards, 28 selected bodies | 2/18 | 12/24 | 17/48 |
| Prior four Twitch boards, 17 selected bodies | 0/9 | 7/32 | 7/64 |

One-to-one IoU ≥0.50 against independently frozen, partial source-local boxes. Four additional videos for the fresh cohort were preselected and none dropped: the fourth was a genuine carousel, explicitly excluded by the external scene gate and excluded from timing. The fresh VODs span previously seen creators, not four new creators. There is no automatic phase classifier in this detector. Unmatched to annotations does not mean a confirmed false positive. Top 8 improves recall but still misses 44 of 70 reviewed bodies across the ten boards, and emits 54 proposals not matched to those partial references. Fresh median/p95 file-decode-through-top8 44.6/73.7 ms vs 15.5/29.4 ms for the prior, on a shared CPU. This is a candidate-queue experiment, not a production state writer.

`python -m unittest -v test_ridges` uses generated-only fixtures. `locate(im, cap=8)` accepts a Pillow image at a thumbnail-like size and returns source coordinates. References and real thumbnails are not distributed.
