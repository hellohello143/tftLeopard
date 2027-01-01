# Predeclared item-slot chroma robustness control

This is an original procedural item-like geometry experiment only, no Riot
assets, current TFT screen labels, independent gameplay cases or canonical
object identity. Test generator is separate from the existing training
generator; independent renderer truth is its construction, not model
predictions. The diagnostic isolates grayscale and low-chroma robustness.
Train matched ExtraTrees 64 trees, max depth 14, min leaf 3, balanced, seed
32831, same 360 training scenes and slot count (existing synthetic seeds
1000000..1000359). Baseline uses current frozen classifier, control re-fits
unaltered synthetic scenes, augmented classifier transforms original scenes
deterministically by chroma scale [0, .25, 1, 1] repeated. Both matched fits
reuse existing frozen box regressor and score cutoff; no threshold tuning.
Each test condition reports independently. New renderer has 40 fresh
seeds 9930100..9930139, each with 12 known construction labels and noisy
hints, evaluated under chroma scales 1, .25, 0. These three views are paired,
not independent. Existing generator controls use 24 new IID seeds 9940200..
9940223 and 24 shifted seeds 9940300..9940323; normal color to measure regression.
Report confusion, macro-F1, correct state, unknown-to-visible errors, visible
state+box IoU≥.50 and diagnostic per-frame prediction p50/p95 for all arms.
Do not tune on held-out outputs or promote merely because one condition
improves; require coherent independent-style gain, no visible-state or
unknown safety degradation in normal color controls. No weights, drawings,
private inputs or single-case predictions published by this experiment.
