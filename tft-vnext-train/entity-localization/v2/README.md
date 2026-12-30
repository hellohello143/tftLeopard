# V2 domain-randomized candidate detector (experimental)

V1 is preserved in the parent directory. V1 showed substantial improvement in generated test layouts but worse localization of legacy RF100 body boxes. V2 addresses this with **pure procedural domain randomization**, not real-image retraining. Nothing here understands a champion name, actual game health, hex occupancy, or complete inventory. Candidate scores remain synthetic and uncalibrated for real footage.

Differences: one-third original generated training profile; two-thirds independent abstract renderer with varied strip widths independent of body geometry, marker/body alignment, shape/gradient, optional dark backing, thin segmented strips, unrelated UI strips, background textures, scale/blur/JPEG and geometric silhouettes. The model adds fixed-scale contextual lower-body bands and local backing dark-runs. Calibration is synthetic-only, with a separate seed range and objective averaging marker and body F1 at IoU≥.50 across original and randomized calibration scenes. This is not based on actual screenshot colors, labels, or imagery. It was designed after the V1 diagnostic showed a domain gap; the historical 12 cannot be called blind V2 validation.

V2 benchmark repeats the exact original fixed synthetic test seeds and all 12 hash-verified RF100 historical diagnostics. It also includes component ablations fixed in advance:
- learned marker gating + fixed heuristic body geometry (is the problem regressor geometry?);
- fixed heuristic marker gating + learned body regression (is the problem classifier domain shift?).

No ablation result changes the trained model or calibration threshold. The fresh randomized-domain test seeds 700000–700079 are disjoint from both variants' training and calibration and are evaluated by both versions using fresh generated queries; the generator family is present in V2 training, so this is a within-family evaluation, not a game benchmark.

Run training, tests, benchmark as with V1 in this directory. From the parent directory, run `python fresh_domain_benchmark.py --model v1` and separately `python fresh_domain_benchmark.py --model v2`. Exact numeric forest weights and per-frame coordinate outputs are provided, no visual assets are bundled.

**Release status:** experimental candidates only. A modern real-VOD training corpus and independent real-game annotations remain required before promotion. A synthetic or diagnostic improvement cannot create a trusted ontology observation; label-relative unmatched boxes are not complete background ground truth.
