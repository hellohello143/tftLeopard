# Dense Set 19 current 3D reference bank: offline research checkpoint

The earlier compact bank and its negative real-visual transfer are preserved.

A new geometry-quality-only render pass uses robust 2nd–98th percentile evaluated mesh vertex bounds, brighter fixed lighting, ten gallery camera/pose configurations and three disjoint heldout configurations. All 94 canonical IDs now have at least ten usable gallery views, including repaired Graves. There are 105 exact 19.2 source GLBs, 1,355 unique checksum-verified render views (927 with actual animation tracks), 1,042 usable gallery and 309 usable heldout views. Eighteen animation track opportunities are absent, four unusable low-alpha gallery renders are excluded and eight predetermined quality-only supplemental views repair coverage. Nothing here represents 1,355 live gameplay frames.

## Separate dense MobileNetV3 reference experiment

The [explicit Apache-2.0 MobileNetV3-small ONNX feature model](https://huggingface.co/t9749/mobilenetv3-small-features-onnx) is a pinned 3,064,598-byte model derived from [Apache-2.0 timm MobileNetV3](https://huggingface.co/timm/mobilenetv3_small_100.lamb_in1k). The local input is a 224×224 still crop. Frozen features and actual generated reference vectors remain private. We also fitted a local linear classifier on 1,042 generated model-reference observations, 94 labels, 96,350 parameters, approximately 0.38 seconds CPU time. No source screenshots have entered reference-feature training or calibration. The model has not been permission-cleared for redistribution or operational use.

| Dense generated ordinary heldout pose queries | Top-1 | Top-3 | Correct admitted | Wrong admitted | Withheld |
|---|---:|---:|---:|---:|---:|
| Palette retrieval | 254/309 | 299/309 | 106 | 2 | 201 |
| MobileNetV3 nearest | 205/309 | 256/309 | 111 | 10 | 188 |
| Fixed MobileNetV3/palette fusion | 266/309 | 295/309 | 140 | 4 | 165 |
| Private linear classifier | 226/309 | 264/309 | 22 | 0 | 287 |

Stress and separate canonical-ID OOV evaluation are reported in the aggregate. MobileNet backbone p95 is about 6.9 ms per crop during batched evaluation, not full detector, crop localization or end-to-end frame latency.

**Actual current board identity remains unsolved.** The seven earlier staged body crops are now seen-development regression, not a new test; best top-three agreement is 2/7 and every variant withheld all seven. The repeated December contextual K'Sante candidate entered top-three for two variants and was withheld. A separate fresh December creator contextual Baron candidate was not among any MobileNet variant's top-three, and every version withheld. Neither contextual showcase is direct tooltip identity truth or an established match-level independent gold label. No trusted identities were emitted.

The 2D shop-icon reference matcher is a separate, stronger lane. In four displayed December 21 Mobalytics Set19 guide previews (one likely source session), of 16 legible printed shop names, 16 top-1 correct, 14 correct admitted, 0 wrong, 2 withheld, and four sold/hidden slots were not scored. Original asset requests were forbidden; the displayed public preview bytes are resized, not independently verified native originals. The capture date and exact patch are unverified. Across three different source groups (one capture-patch-unknown board, one Riot November staged board, one December publisher guide) 26 visible named shop slots all rank correct, 21 admitted, 0 wrong, and 5 withheld. The source groups do not establish independent matches, and none of this is a release-grade 95% body-recognition claim.

## Reproducibility
Use the prior exact pinned metadata, verified local source assets and private-only usage scope. Run:

    python fetch_pretrained_feature_models.py --model mobilenet
    blender -b -t 2 --python render_3d_dense.py -- --full --resume
    blender -b -t 1 --python render_3d_dense.py -- --full --quality-extra --key kobuko19 --key draven19 --key kennen19 --key ashe19
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python dense_feature_eval.py --backbone mobilenet
    python save_private_dense_classifier.py --backbone mobilenet

ONNX Runtime must be installed locally before feature extraction. All derived game-reference embeddings, private classifier weights, source files, renders, source image crops and per-row diagnostics are excluded from public release. Only original code, factual source pointers and aggregate results are published. This is an offline post-game reference experiment, not live game assistance. See the Riot and CommunityDragon scope notes in PUBLIC-README.md.
