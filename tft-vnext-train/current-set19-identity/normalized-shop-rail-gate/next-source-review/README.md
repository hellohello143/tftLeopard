# Next-match transfer — rejected
The original normalized rail gate is a same-source geometry diagnostic that did not transfer. Three preselected December26 rendered stills at 768×403, from a different publisher-claimed match/date/patch (19.2 versus previous claim 19.1c), but the **same publisher and creator**. The independent reviewer saw the source pixels alone, no predictions or template, and froze exact source hashes, delivered content bounds, visible shop status and eight directly bounded card-face rectangles (two occluded slots had no rectangle; excluded from geometry denominator). The measured displayed canvas is complete as observed, not a verified original game viewport or native capture. No eligibility for training, official accuracy qualification or public media distribution.

| Reviewed scene class | Source frames | Bounded indexed card faces | Gate geometry proposals | IoU≥0.5 / exact boxes |
| --- | ---: | ---: | ---: | ---: |
| Complete shop | 1 | 5 | 0 | 0/5 / 0/5 |
| Partial visible shop | 1 | 3 | 0 | 0/3 / 0/3 |
| Verified no visible shop | 1 | 0 | 0 (no false proposal) | n/a |

All three had compatible measured rendered aspect, but all withheld at rail-or-gap support. Thus the new-match gate recall is **0/8** (all misses are abstentions), and there were zero proposals on one verified negative scene. The unchanged original native 640/1280 geometry also refused these three 768×403 inputs as unsupported. This is not an accuracy equivalence claim for supported native sizes. Two partially occluded slots are unscorable, not empty or negative. No rerun, threshold change, or manual-box-assisted proposal. Timing median 5.854 ms including source decode/hash/geometry, max 10.870 ms; not a throughput guarantee.

**Decision:** Withhold wider use. Initial 15/15 same-match card rectangle diagnostic does not establish even same-creator transfer. A geometric rail signature might have useful context, but fixed rendered-profile transfer is unsupported by this result. Future work needs distinct creator, source-qualified measured geometry with representative viewport/aspect/layout variation and negative screens. Do not tune based on these three and claim independence.

**Replay:** Fix the source and independent manual receipt digests as in evaluate_transfer.py. Gate/profile/first-study manifest and original geometry sources are pinned; parser maps blind review's one-based slot indices and omits null partial ROI before scoring. Every source and reviewed card crop RGB hash is checked. All absent aggregate counter keys represent zero. Actual raw frames/annotation rows/individual candidates and content never ship.
