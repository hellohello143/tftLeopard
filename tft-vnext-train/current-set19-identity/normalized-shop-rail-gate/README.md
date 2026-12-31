# Cross-axis rail guard for a reviewed rendered shop profile

An optical geometry hypothesis, separate from the native dark-divider route. It requires the **caller to supply an explicitly reviewed profile and displayed content rectangle**, exact image bytes, matching aspect ratio and full normalized pattern. Actual native viewport or current production game layout cannot be inferred from the input. It freezes a five-card template from a single 1000×525 rendered December development image, adds both horizontal rail contrast and repeated dark-gap/flank evidence, and returns geometry proposals only. No OCR, identity, empty, ownership or visibility authority. Do not expose a guessed or unreviewed viewport as a verified one.

| Cohort | Gate accepts | Exact annotated boxes recovered | Original automatic geometry |
|---|---:|---:|---:|
| One calibration screenshot | 1/1 | 5/5 | 0/1 (unsupported size) |
| Three additional same-match screenshots | 3/3 | 15/15 | 0/3 (unsupported size) |
| Previously reviewed no-shop drag screenshot | 0/1 | no emissions | 0/1 (unsupported size) |

Every positive rectangle equals the prespecified template; it **is not** independent evidence of localization accuracy. The ungated template would also have produced all twenty exact rectangles but would emit five unsupported geometry boxes on the no-shop control. Gate withheld those in this one actual negative. Three proposed rectangles in the four positive stills correspond to explicitly empty displayed slots; geometry candidates have no occupancy value. Same pre-reviewed creator/claimed match, no independent group. Source images are web-tool rendered derivatives, not native captures; source claiming 19.1c is not a verified build. The original 640/1280 router is unchanged and correctly rejects 1000×525. No accuracy or speed comparison with native supported inputs, no tuning to editorial scenes, no training, no qualification.

Five source runs including decode, hashing and geometry had median 8.72 ms and max 71.43 ms; small, shared-CPU sample, not steady-state throughput. Eight generated tests check false dark-column-only and rail-only support, flat-gap rejection, exact source/viewport binding, unknown visibility and offset handling. A deliberately exact geometric synthetic lookalike passes as a geometry candidate, proving the limitation: *the signature is not semantic evidence that a shop exists*. Need separately reviewed source-diverse, true current-build, positive/negative and viewport-shift sets before any production claim or wider profile; still-only tests not temporal.

Run `evaluate.py` against the exact existing private acquisition directory, new output path, and pinned existing source dependencies. No raw images/crops, per-scene labels/predictions, or private source URLs publish.
