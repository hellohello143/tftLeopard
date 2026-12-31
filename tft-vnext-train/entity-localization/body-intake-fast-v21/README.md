# Prepare visible-body training splits once per source

An optional, offline steward command for large sets of authorized frames. This replaces the v2 **preparation** step only. Existing trainer, calibration, locked evaluator, manifests, receipts, rights gates and historical files remain unchanged. It does not perform recognition or grant training rights.

From this directory in the repository:

```sh
python -B prepare_fast.py manifest.json private-source-root new-private-splits --allow-private-output
python -B -m unittest -v test_prepare_fast.py
OPENBLAS_NUM_THREADS=1 python -B benchmark.py --frames 600 --repeats 4
```

Use Python 3.12 and Pillow; fixture tests and the benchmark also use NumPy. Per-image validations are frozen from the neighboring v2 body contract; the test suite compares the validation AST outside the duplicate index. Use the exact sibling dependency versions in the release inventory, not similarly named third-party modules. Run in a fresh local Python process. Store complete source manifests, reviewer annotations, rights records, and split files privately, and continue pinning the receipt SHA when training. The existing trainer still independently verifies its inputs.

## What changed

V2's steward first validates every source, then invokes COCO export for each of three splits, each of which revalidates the *whole input* before checking for ignored or unreviewed regions. The result isn't used: the steward writes the original reviewed split rows. This version validates every source once, directly performs the same full-frame/no-ignore check for every supervised row, and emits the same four output documents. Diagnostic-only rows still undergo integrity and cross-partition checks but aren't supervised. No source hash or decoded-image cache survives the run. As with v2, use an immutable source directory while sealing; files altered after inspection are detected when the downstream loader rechecks them.

The reference scans each earlier cross-partition 64-bit difference hash. We index four independent 16-bit blocks per partition. At Hamming distance zero to three, at least one block must match. Only matching-bucket candidates require an exact 64-bit distance check. A block match alone never causes rejection. Exact source SHA and declared creator/video/match/duplicate-group checks remain separate. Same-partition dHash similarity is not a cross-partition rejection. Memory is proportional to distinct fingerprints; heavy bucket collisions can still make checks quadratic. The existing dHash test is only a risk screen, not proof that matches or creators are independent.

## Measured scope

[Generated benchmark](GENERATED-BENCHMARK.json): 600 original 128×80 noise PNGs, 200 per partition, four alternating-order timed runs after one warmup per implementation. Median **1.528 s → 0.462 s (3.30×)** for full manifest read, validation, decode/SHA, split serialization, receipt and disk writes. Four output files byte-identical on all repeats and on the preexisting six-frame generated smoke manifest. Decodes **2,400 → 600**. For this corpus, cross-partition full 64-bit distance checks **480,000 → 26**. Decodes were independently verified on the 12-frame regression fixture. Timings depend on CPU, raster, input distribution and filesystem; source image creation is excluded.

Twelve tests exercise 43,745 Hamming neighbors at distance ≤3, distance 4, collision-heavy and mixed partitions, randomized brute-force equivalence, field-validation parity, both implementations' rejection of invalid permissions, metadata, regions, exact/near duplicates and split leaks, output byte parity, and compatibility with the original trainer's split-loading code. No real image was used for these measurements; this is not an inference-speed, training-quality or held-out accuracy result.
