# Exact CTC transcript probability versus greedy emitted-character score

**Diagnostic only; no model decision changed.** The existing pretrained reader greedily collapses framewise argmax token IDs and averages confidence over emitted nonblank token positions. Its mean is not the probability of a whole transcript. This study adds an independently tested exact CTC forward marginal for any fixed token string. Dynamic programming sums the probability of **every path** which collapses to that target, with explicit blank and repeated-symbol transitions. It does not enforce a vocabulary grammar beyond token-ID range, choose a legal target to replace an invalid result, or perform calibration. The full model distribution is conditional on the image and model, not an empirical estimate of correctness. The legacy threshold is unchanged.

A separate width-4/top-5 unconstrained prefix beam generates comparison hypotheses, not exact top-N strings over the entire alphabet. The greedy transcript, empty string, and all final shortlisted strings are scored by exact forward marginals; duplicate targets are removed. The difference between greedy log mass and the best **listed** alternative is a diagnostic margin, not a global second-best posterior. Residual outside the finite scored set is retained and includes all unlisted possible transcripts, both legal and invalid. Never normalize probabilities onto that shortlist. The known literal generated input is also scored separately when representable, never fed to candidate discovery, and is distinct from grammar-normalized semantic correctness.

## Validation

Eight tests include exhaustive brute-force enumeration for generated toy posterior tensors over 2–4 symbols and 1–5 timesteps, multiple targets, repeated characters requiring blanks, ties, zero probabilities, impossible strings, malformed probability matrices, long log-space underflow resistance, complete output-set recovery by deliberately unpruned tiny beam, and probability residual accounting. A tied 4×3 toy gives deterministic greedy blank transcript (mass 1/81=0.0123457), while one shortlisted nonempty alternative has exact mass 15/81=0.185185. This proves greedy path is not always most probable collapsed string. The production beam is deliberately bounded and does not make global-optimality claims.

## Fixed artificial crop observations

No new input generation or game-image processing. All 188 previously fixed generated clean-canvas oracle crops, three fixed magnifications each, same pinned Apache-2.0 official v5 mobile graph/dictionary and project's compact preprocessing; 564 in-memory posterior traces. Each graph output is a nonnegative posterior; rows normalized explicitly for probability computation, preserving greedy argmax. Original selected-symbol mean uses the unchanged raw posterior values. Three-view parser output counts replicate the prior benchmark: English 26 exact/10 withheld, JP 20 exact/16 withheld, TW 11 other supported prefix with correct numeral/25 withheld, all 80 invalid controls withheld. No raw sequence prediction, image, posterior, or model asset stored in this source packet.

First diagnostic run:
* Greedy emitted-symbol mean median 0.9203; exact same greedy transcript probability median 0.5425; individual greedy path median 0.5014. 279/564 traces had original mean ≥0.85 and marginal <0.85. This is a descriptive comparison at the existing threshold, not a new proposed threshold.
* In 11/564 traces, an alternative in the bounded unconstrained shortlist has strictly greater exact transcript probability than greedy. This does not mean that alternative is correct.
* Median residual probability outside the finite compared set is 0.1177 (95th percentile 0.8191). The median log margin to the strongest compared alternate is 1.0748; no claim about unknown global candidates. 
* Japanese median symbol mean / exact greedy transcript mass 0.8646 / 0.3899; TW 0.8812 / 0.4144; English 0.9187 / 0.4902. The invalid controls can be read with high confidence too (mean / exact transcript mass medians 0.9560 / 0.7179), which is why semantic checks must remain separate. 
* Median extra diagnostic compute 8.24 ms per trace (95th percentile 10.96 ms), excluding model inference, versus 13.08 ms (95th 18.10 ms) recognition graph+normalization per trace. Not complete frame latency, and no runtime enablement suggested.

Second independent process reproduced every count and every rounded descriptive probability statistic exactly; diagnostic CPU p50/p95 8.238/11.043 ms, inference 13.226/17.911 ms.

These are correlated synthetic crop measurements, not independent source observations and not accuracy calibration. Exact sequence probability may be useful in a later externally valid calibration study with disjoint development/held-out samples; this study supplies no correctness probability or justified operating threshold. Keep the legacy default unchanged. No grammar-constrained CTC search or forced valid outputs.

## Reproduce

`python -m unittest -q test_marginal` requires only already installed NumPy. `python evaluate.py` requires the pinned prior artificial generator, fonts, existing source-specific reader dependencies, and the previously retrieved officially licensed local PP-OCRv5 mobile assets. It does not download anything. The prior generator and font hashes are verified, output outcome counts compared against prior v5 source-safe aggregate. Source and aggregate only. No actual footage, source references, model fitting or data training. 
