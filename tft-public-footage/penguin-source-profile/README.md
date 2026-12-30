# Source-bound HUD reader • rendered 1000 × 525 profile

An **offline diagnostic reader**, not a general TFT recognizer. This experiment
uses five previously seen, same-creator development stills described by the
publisher as patch 19.1c. All five are rendered derivatives. Do not infer
native viewport, patch, match identity, calibration, or player availability
from raster dimensions alone. Call only after independently selecting the
correct source profile; the caller must mark all outputs as candidates.

## What changed

The prior level reader expanded its cross-check crop into the UI icon on the
left, leading it to reject four otherwise readable levels. R2 checks the
complete token twice in distinct spatial crops, giving it space on the
right for a possible second digit without including the left-hand icon.
R2 uses direct two-scale recognition for stage, maintains a hard shop-panel
gate for both numeric fields, and verifies expanded four-digit gold tokens
rather than truncating them. No new neural checkpoint was trained.

| Five known dev frames | Baseline R1 | Candidate R2 |
|---|---:|---:|
| Stage exact | 5/5 | 5/5 |
| Level exact | 0/5 | 4/5 |
| Gold exact | 4/5 | 4/5 |
| All visible fields correct / wrong / abstained | 9 / 0 / 6 | 13 / 0 / 2 |
| Warm paired p50 / p95 (ms) | 106.4 / 121.0 | 81.6 / 95.2 |

Each model ran 40 warm full-frame calls on the five decoded images,
alternating baseline/candidate order. Disk decoding is excluded. Repeats are
not new test examples. The shop gate withheld both numeric fields on the
final board. This is 86.7% visible-field correctness **on development data**.

## Failure and stress checks

Unaltered and mild 0.5 px blur: 13/15 correct. JPEG quality 55 and 80%
brightness: 10/15 each. The other fields were abstentions, not wrong values.
Erasing one field at a time withheld 15/15 erased fields; 5/5 unsupported
image sizes were declined. Synthetic erasures are not testing real scout
or combat screens. No independent hidden-field validation on these five
frames, or cross-creator/patch acceptance claim. Twelve other screenshots
are reserved and were not evaluated.

## Developer entry points

- `predict.py`: baseline, using the project's existing local OCR readers.
- `predict_r2.py`: repaired source-specific recognition policy. Call
  `predict(PIL.Image)`, after selecting this profile; all values are research candidates.
- `eval_r2_dev.py`: exact five-development-frame manifest only, asserts bytes
  then scores pinned predictions and performs paired timing.
- `stress_r2_dev.py`: source-local, correlated perturbations and erasure controls.
- `dev-r2-scored-aggregate.json`, `dev-r2-stress-aggregate.json`: audited aggregate results.

The public source alone does **not** contain creator screenshots, private
source geometry, per-frame labels, or external recognizer weights. To
rerun the private benchmark, use the owner's existing authorized local
artifacts and prior native-direct and native-highres modules. Do not put
private manifests or diagnostic media into the public repository.
