# Fresh high-resolution board proposal transfer
Six original 1280×720 public static previews, six distinct source VODs (not capture-native/temporal proof), no resolution upgrades of previously seen low-res body test stills. Manually reviewed source-only board and bench shapes, all source/crop SHA verified and labels frozen before prediction. 61 selected body references, including 50 clear and 11 partial/effects-obscured. 19 local bench references and 45 visually supportable contact points. Actual visible body boxes, not canonical unit identities or inventory; source scene and drag-grid context independently reviewed. Preserved separate ambiguous regions, no neutral monsters/tactician/overlay portrait claimed as champion. References incomplete.

| Method | IoU≥.50 matches / 61 | Proposals | Clear matches / 50 | Bench matches / 19 | Decode+geometry p95 ms |
|---|---:|---:|---:|---:|---:|
| Native marker | 10 | 42 | 9 | 3 | 68.0 |
| Unsaturated rail | 7 | 42 | 6 | 3 | 133.4 |
| Native + rail union | 17 | 79 | 15 | 6 | 163.9 |
| Halfscale frozen ridge top 8, boxes restored | 23 | 48 | 20 | 8 | 42.9 |
| Halfscale frozen ridge top 16, boxes restored | 25 | 96 | 21 | 8 | 38.8 |

No threshold/model fitting or tuning. Halfscale applies unchanged previously tested 640×360 method to the source resized bilinearly to 640×360; candidate boxes mapped ×2 back to exact original coordinates. Top 8 increases source-local body recall but still misses 38/61 and emits 25 unmatched-to-reference boxes. Top 16 adds only two matches and greatly increases unmatched queue. Strict contact residuals on matched reviewed points only: native 25.39px median for 8, halfscale top8 10.0px median for 19; different matched subsets, not a paired contact-accuracy claim. Two visible drag-grid source controls: native4/18 vs half8 7/18, 9 vs 16 proposals, p95 62.2→32.8ms (few shared-CPU calls; not stable full FPS). No machine positions confirmed; active drag/held/overlay scenes are not verified deployment. No automatic identity, items or occupancy.

Run python -m unittest -v test_transfer for generated matching checks; transfer.py requires the locally trusted prior source modules, prior artifacts and approved private reference manifests. This package contains original code and aggregate only, not private source labels or media.
