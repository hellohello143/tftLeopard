# Alternate low-saturation health-rail detector

A colored segment may be missing, dim, or incomplete. This diagnostic finds
pairs of narrow horizontal edges and ranks them with an ExtraTrees verifier
trained on **original procedural proxy scenes only**. The output is an unknown
body proposal, not a champion name, equipment, health value or cell assignment.

## Reproduce the generated-data research model

From this directory with the standard Python research dependencies (NumPy,
SciPy, Pillow, scikit-learn and joblib):

```sh
python -m unittest -v test_rails
python train_rail.py --out generated-model.joblib --report proxy-report.json
```

Only use a model you generated or obtained from a trusted source. Opaque
weights, raw images and individual real-source annotations are **not** part
of the public package. Import `detect(image, artifact)` for local diagnostic
use. The private replay entry point requires original frozen source manifests
and bytes. The original prior detector remained unchanged.

## [Measured real still results](public/real-aggregate.json)

Each pair of numbers below represents matched reference bodies / total
proposals; matching is one-to-one IoU at least 0.5. References are incomplete,
so unmatched is not synonymous with false positive.

| Cohort | Reviewed | Prior | New rail | Union |
|---|---:|---:|---:|---:|
| BoxBox, declared 19.2 / 19.2B (2 stills, 1 creator) | 5 | 0/1 | 4/9 | 4/10 |
| Keane sparse scout board plus bench (1 still) | 5 | 0/2 | 2/7 | 2/9 |
| Keane carousel offers, no visible champion health rails (1 still, same VOD) | 9 | 0/6 | 0/3 | 0/9 |
| Korean zoomed/cropped combat, selected positives only (2 stills, 1 VOD) | 14 | 8/23 | 0/22 | 8/45 |
| Full-board development previews (18) | 221 | 30/155 | 20/171 | 48/321 |
| Penguin full-board guide previews (5, 1 creator) | 55 | 12/38 | 17/42 | 26/80 |
| GGFactory editorial playfield crops (4) | 19 | 11/14 | 0/21 | 11/35 |

The union recovers additional bodies on some source layouts, at a considerable
cost in speed and unmatched proposals. On the 18-board set, holding 321
proposals to recover 48 regions is not suitable for an automatic game-state
writer. The rail is a research fallback, not a replacement for the prior or a
production claim. Sample timings include file decode and geometry only; shared
CPU timing, not trained unit recognition, complete HUD latency or video FPS.
No protected audio, video playback, or identity inference is needed for these
source-local still diagnostics. The two Keane images show Dec 28 on screen;
the source publication is separately dated Dec 29.

[Synthetic calibration](public/synthetic.json): 65 fit scenes and 4,593
candidate rows, independent 15-scene calibration and 15-scene proxy test.
Candidate-classifier proxy test F1 was 0.899. This is not an in-game accuracy
or an end-to-end detection rate.
