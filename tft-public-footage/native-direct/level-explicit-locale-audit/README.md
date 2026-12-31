# Explicit Japanese source-locale routing: rejected candidate

**Do not promote.** This optional diagnostic wraps the historical optional V2 semantic reader; it is not the project's production/default reader. A dedicated caller can provide exact independently established locale metadata `ja_JP` bound to the exact decoded RGB frame. The local verifier checks schema, exact spelling, 640×360 RGB mode/shape and recomputed digest, not authenticity of the upstream evidence. A caller must establish genuine explicit source locale by non-OCR means; the experiment uses fabricated source-locale metadata and does not claim independently verified languages of past captures. All missing, invalid, unknown/mixed and other-locale inputs retain original model and record. A plausible but incorrectly asserted source locale remains a risk; it is not inferred or automatically corrected from OCR. 

On the explicit JA branch, original own-shop gate, row proposals and independent tiny digit verifier remain. Official pinned PP-OCRv5 mobile compact (existing verified local asset from previous experiment) reads the complete proposed label in three magnifications. At least two high-confidence exact Japanese lexical readings are required, and any competing parsed label vetoes that row. The numeral must agree with an independent original digit readback and no previous accepted numeric contradiction is permitted. All other fields are untouched. No bare digit, unsupported script, fuzzy replacement or locale guessing. No local weight fitting or deployment.

## Results

The 63 correlated cases comprise 18 artificial positive labels on the previously used two historical live-development backgrounds, 18 identical images with absent or deliberately wrong locale metadata, 20 artificial malformed/rank/numeric label controls, and seven previously designated hidden-level development scenes. The last group uses deliberately fabricated bound JA claims to exercise scene withholding only, not actual language. All actual-image use is prior local development diagnostic only. No new/forward cohort or native qualification data opened.

| Group | Existing optional V2 correct/withheld | Explicit locale routed correct/withheld |
|---|---:|---:|
| EN six proper labels | 1/5 | 1/5 |
| TW six proper labels | 1/5 | 1/5 |
| JP six proper labels | 0/6 | 0/6 |
| JP six, locale absent | 0/6 | 0/6 |
| EN six, wrong bound JA | 1/5 | 0/6 |
| TW six, wrong bound JA | 1/5 | 0/6 |
| 20 artificial negative labels withheld | 20 | 20 |
| Seven old hidden cases withheld | 7 | 7 |

No wrong numeric output or false admission measured. All 18 correctly non-JP or missing-locale cases have exactly the same complete original record (excluding elapsed time). Stage and gold fields were exactly preserved for all 63 comparisons, 126 field records. Five invalid-evidence controls also returned exactly the baseline record. In JP, four generated source proposals were available, two cases had none; v5 performed 12 lexical reads, none reached corroborated exact Japanese lexical admission, and no original independent digit readback was triggered. No better numeric recall than the original. The clean artificial oracle gains from previous study did not transfer to these different actual-background generated substitutions. Authentic locale provenance matters: incorrect but validly bound JA metadata caused losing two previously correct EN/TW values, despite no false candidate. A valid digest alone is not a locale certificate.

First independent warm CPU timed run (2 balanced repeats per case and arm): JP proper six cases 12 calls/arm p95 nearest rank 79.367→110.306 ms; all 45 JA-bound cases (incl. wrong-hint and negative controls) 90 calls/arm p95 81.284→111.384 ms, p50 59.543→84.853. Original routes 36 calls/arm p95 80.212 vs 77.521 ms, identical decisions; timing noise, no performance gain. Hidden group had no v5 calls. End-to-end model call timing on already decoded images, not capture or decode, not a representative qualification benchmark. This variant neither rescues observed generated errors nor meets the latency target on its JA-bound group. Keep current default unchanged.

Second independent run exactly replicated all outcome counts and audit counts. JP group p95 90.572→133.305 ms; all JA-bound calls p95 87.149→126.025 ms; original-route p95 84.401 vs 114.616 ms with identical outcomes. Timing variability reinforces that no route should be promoted.

## Reproduction and limitations

Run `python -m unittest -q test_locale`; eight generated/mock branch tests cover exact source binding, unsupported evidence, default parity, lexical disagreement/locale, contradictory prior and independent digit checks, and hidden scene skip. `python evaluate.py` requires existing private historical development fixtures, fonts, pinned baseline code and original plus verified official mobile model asset. It emits only aggregate counts and timings. No weights, source images, labels by frame, or source identities are distributed. The synthetic substitution labels and fabricated locale metadata are not truthful game annotations. Real low-res Japanese and Chinese source acquisition with independently frozen whole and digit crops/locale evidence and a distinct held-out split is still required. 
