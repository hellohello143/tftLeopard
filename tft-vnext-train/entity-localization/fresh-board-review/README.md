# Five untouched Twitch frames: field + bench body geometry
This is a new test of an **unchanged** thumbnail-ridge detector, not a post-hoc tuning experiment. Five VOD files from two streams not present in the earlier 30-board thumbnail body benchmark. Source SHA and predictor hash fixed first; 50 selected body boxes, 46 approximate visible health-rail points and 16 visibly supportable native-pixel ground contacts separately annotated before model predictions. All five inputs included. Partial references; unit identities and equipment not labeled.

| Method | Matches / 50 | Proposals | Unmatched to reviews | p95 ms |
|---|---:|---:|---:|---:|
| Previous marker | 7 | 29 | 22 | 25.1 |
| Thumbnail ridge top 8 | 25 | 40 | 15 | 16.2 |
| Thumbnail ridge top 16 | 33 | 80 | 47 | 25.7 |

True matches require one-to-one body IoU ≥0.50. Top 8 still missed 25/50. “Unmatched” is not a confirmed false positive. Among eleven top-8 matched boxes with independent reviewed ground-contact evidence, the projected bottom-center differed from that contact by a median 5 px. This does not establish correct hex assignment, inventory, or tracking. Other frames and conditions may behave differently. Timings are 15 postwarm calls per arm on a shared CPU for decode through proposals, without OCR/identity. The privately shared annotated image and two source-specific competitor lists are not part of this public release. No third-party pixels in the allowlist.
