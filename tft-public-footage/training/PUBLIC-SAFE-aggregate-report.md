# Real-source still-image OCR adaptation experiment

**Status: private research fine-tuning completed, not a production model or full-video system.** This round used 49 independently hash-verified TFT full-client screenshots from the RF100 dataset's original source TRAIN partition, pinned CC BY 4.0 mirror revision bb86f9450fffa8b0ad4a012b9c41ef7487341aa7. No real video, audio, or publicly redistributed screenshot was fetched. Dataset-license provenance does not on its own establish every upstream right; the adapted weights and row-level evidence remain private pending rights review.

The 49 stills produced 147 manually reviewed field opportunities. New filename-date partition: 35 source images for train (85 readable, 20 hidden), 7 for calibration (19 readable, 2 hidden), and 7 held out (21 readable, 0 hidden). All prior 24 diagnosis-image SHA-256 hashes were excluded, and one exact visible crop duplicate crossing the new split was excluded from fitting. Actual supervised fitting used 104 different annotated fields: 84 readable and 20 hidden. Filename-date groups do not prove independent players, creators or matches. Two independent agent visual/manual readings (not human annotators) agreed exactly on all 21 held-out values, visibility states, reviewed ROI coordinates and pixel hashes.

Three real-still fine-tuned models were trained from previously synthetic-only checkpoints. Each field used ten fixed epochs, low-rate optimizer, anchor-to-pretrained weights and procedural replay. Real samples were drawn repeatedly during fitting; repeated draws do not count as newly independent observations. Outputs are candidate-only, not calibrated production values.

| Same held-out 7 images (21 visible fields) | Correct | Incorrect accepts | Abstain |
|---|---:|---:|---:|
| Frozen prior stage/level/gold checkpoints | 17 | 0 | 4 |
| Actual fine-tuned checkpoints at unchanged operating scores | 20 | 0 | 1 |
| Fine-tuned, attempted conservative real calibration | 0 | 0 | 21 |

Per-field prior -> adapted: stage 7/7 -> 7/7; level 3/7 -> 6/7; gold 7/7 -> 7/7. The tiny calibration sample could not establish the requested nominal 1% selective error bound, so the conservative-calibration arm abstained on all 21 held-out opportunities. There are no hidden fields in this new test; it cannot establish hidden-field false-accept risk.

Two older sets of 12 previously examined historical stills were rechecked as seen-development regression only. Previous development: prior 28 correct, 1 wrong, 3 abstain -> tuned 29 correct, 1 wrong, 2 abstain. Previously fresh (now seen): 27 correct, 3 wrong, 2 abstain -> tuned 30 correct, 1 wrong, 1 abstain. Both arms withheld all eight hidden opportunities across these two sets. They may share source sessions or dates with real training; no generalization claim.

This is a meaningful but very small real-image transfer experiment. Do not promote to automatic annotation or describe accepted precision as certified. Next: get independent creator/match/patch-separated authorized native video, broader hidden/unreadable opportunities, automatic ROI localization and actual risk/coverage calibration. Only original code and aggregate metrics are public-safe until upstream media and derivative-data rights review.
