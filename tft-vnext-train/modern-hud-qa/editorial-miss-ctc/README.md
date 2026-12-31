# Fixed v6 CTC posterior diagnostic: real prior-development misses

The previously disclosed three stage/own-level misses on four correlated prelaunch Set 19 stills have 15 cached recognition-view attempts. Existing compact PP-OCRv6 weights, runtime, source hashes and exact ROI/view preprocessing were used. Each view was evaluated once; its greedy decision and emitted mean were matched against the frozen trace (score tolerance 1e-7). No crop search, new labels, threshold grid, training or output selection.

We reused the previously validated CTC marginal implementation: width-4/top-5 **unconstrained** prefix candidate generation; include greedy and empty; exact forward marginals on these distinct token strings; retain unlisted probability mass. Candidate generation does not consult any ground truth or field grammar. Apply existing grammar afterwards to count matches. Finite list is approximate, not global top-k. Sequence mass is conditional model evidence, not calibrated correctness probability. Level truth is an integer; digit-only exact marginal is not verified whole-label spelling. No text, timestamps, pixels or logits are exported.

| Field | Views | Greedy semantic correct | Greedy clears .90 | Finite list contains correct semantic value | Canonical probe in finite list |
|---|---:|---:|---:|---:|---:|
| Stage | 10 | 2 | 1 | 2 | 2 |
| Level | 5 | 3 | 0 | 3 | 2 |

There were **zero newly recoverable semantic matches in the bounded list** among incorrect greedy views. No listed alternate had strictly greater exact probability than greedy. Median unlisted mass was 40.56% for stage and 13.86% for level. These omissions make it especially important not to infer global absence. No evidence here for replacing the decoder, forcing grammar, or relaxing confidence. On separate fresh current gameplay, obtain independent token and localization review, including concealed HUD and false-candidate controls, before any decision-policy comparison. This is a negative result on prior development observations, not a live benchmark.

Run `python -B audit.py` with the original pinned source/model assets and local dependencies; it emits aggregate JSON only. `python -B -m unittest -q` tests diagnostic logic on toy distributions with no private record access. The existing marginal module independently tested its exact forward recursion against exhaustive enumeration; it is reused unmodified.
