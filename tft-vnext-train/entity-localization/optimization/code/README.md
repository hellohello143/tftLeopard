# Optional 640×640 entity proposal optimization

This is a CPU optimization of the frozen V2 geometric marker model, not new training, a native-resolution detector, an identity recognizer, or permission to produce confirmed facts. It preserves the reference marker candidates and the **learned-marker / heuristic-body** mode. Other modes remain on the original implementation.

Implementation r2:

- Exactly equivalent boolean horizontal opening (1×4) and closing (1×3), including SciPy's asymmetric even-width anchor and false border.
- Integer summed-area tables for 12 contextual regions per chromatic connected-component proposal. Raw color means, luminance moment, dark/saturation fractions and within-region edge differences have the same mathematical definitions as the original float32 crop reductions. Numerical reduction order differs; benchmark absolute feature tolerance 5e-5. The float64 stripe threshold comparison remains the original behavior, including exact threshold rounding.
- Batched frozen-tree traversal preserving the sequential accumulation order. The original hybrid mode computes and then discards the learned body regressor; the optional implementation skips this unused computation and produces the same heuristic continuous body estimates. No model weights changed.

The generated-only tests need the public V2 synthetic checkpoint and source. Run:

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python tft-vnext-train/entity-localization/optimization/code/test_optimization.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python tft-vnext-train/entity-localization/optimization/code/benchmark_proposals.py --repeat 2 --out generated-aggregate.json
```

The private historical parity command adds --include-private --private-detail private-per-frame.json and requires previously authorized local source screenshots and their existing evaluation references. It verifies source SHA, compares feature matrices, exact sorted marker proposals and complete candidate outputs (including rounded scores and continuous body boxes), and reports paired warm latency. The private per-frame details are not publishable by default, and never contain source pixels. Body F1 is reference-relative.

The separate check_stage_router.py independently replays the frozen, private historical HUD scene+visibility+ROI+OCR path on seven earlier and two fresh-exact stills, and its unsupported native reject path. It requires private pinned local artifacts and media, so it is deliberately not part of the generated-only public quick start.

Use only for an opt-in 640×640 evaluation once the exact relevant model hash has been verified, under the existing completed-game authorization and visibility checks. The optimized candidate extractor alone has no media access or rights-grant machinery. Candidate parity across a finite corpus is not a proof for every possible input. Do not infer current native geometry, game state, identity, or full VOD throughput from these timings.
