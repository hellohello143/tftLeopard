# Source-audited, paired 30-board result
Retrospective union of six earlier body diagnostics, not a never-seen holdout. 31 unique source file hashes and all crop hashes verified. 30 distinct board video previews from ten creators plus one excluded carousel. 247 selected body references, not 247 identities or exhaustive board inventories. Each arm used the same frame and annotation, with one-to-one IoU ≥0.50. The later fresh five-video cohort is deliberately not pooled.

* Prior: 19/247 selected bodies, 124 proposals.
* Thin-ridge top 8: 79/247, 240 proposals. 168 misses, 161 unmatched to selected boxes.
* Thin-ridge top 16: 106/247, 479 proposals. 141 misses, 373 unmatched.
* The top-8 increment was +24.3 percentage points in selected-body recall. It improved all ten sampled creators by total number of hits, and improved 23 frames, tied six, and lost one. A paired bootstrap resampling the ten observed creator clusters had a 95% interval +20.5 to +30.2 points. This quantifies variability **within these convenience-sampled creators**, not representativeness of players overall. Proposals also increased; full precision, champion identity and total-game accuracy remain unmeasured.

The public JSON is counts only. Run `python -m unittest -v test_cohort` for three reproducible bootstrap fixtures. The replay additionally requires permitted private prior references, compiled detector components and source inputs.
