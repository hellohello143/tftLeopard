# Historical screenshot development diagnostic

Known 12 historical stills; 36 exact reviewed crop fields of which 32 visible, four hidden. Formerly-unused subset is now development-only. No externally valid performance/training rights claim.

| Model | ROI changes | Visible correct / 32 | Visible wrong | Visible abstained | Coverage | Accepted precision (visible) | Hidden false accepts / 4 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pretrained-PP-OCRv6-tiny-synth-gate-090 | 0 | 11 | 0 | 21 | 34.4% | 100.0% | 0 | 24.095 |
| pretrained-PP-OCRv6-tiny-exploratory-085 | 0 | 22 | 0 | 10 | 68.8% | 100.0% | 0 | 23.288 |
| posthoc-dev-union-PP-090 | 0 | 23 | 0 | 9 | 71.9% | 100.0% | 0 | 912.977 |
| posthoc-dev-union-PP-085 | 0 | 29 | 0 | 3 | 90.6% | 100.0% | 0 | 917.189 |

## Per-field visible counts

| Model | Field | Correct / visible | Wrong | Abstained | Hidden false accepts |
|---|---|---:|---:|---:|---:|
| pretrained-PP-OCRv6-tiny-synth-gate-090 | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| pretrained-PP-OCRv6-tiny-synth-gate-090 | lobby.level | 2 / 10 | 0 | 8 | 0 |
| pretrained-PP-OCRv6-tiny-synth-gate-090 | economy.gold | 9 / 10 | 0 | 1 | 0 |
| pretrained-PP-OCRv6-tiny-exploratory-085 | phase.round_raw | 2 / 12 | 0 | 10 | 0 |
| pretrained-PP-OCRv6-tiny-exploratory-085 | lobby.level | 10 / 10 | 0 | 0 | 0 |
| pretrained-PP-OCRv6-tiny-exploratory-085 | economy.gold | 10 / 10 | 0 | 0 | 0 |
| posthoc-dev-union-PP-090 | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| posthoc-dev-union-PP-090 | lobby.level | 7 / 10 | 0 | 3 | 0 |
| posthoc-dev-union-PP-090 | economy.gold | 9 / 10 | 0 | 1 | 0 |
| posthoc-dev-union-PP-085 | phase.round_raw | 9 / 12 | 0 | 3 | 0 |
| posthoc-dev-union-PP-085 | lobby.level | 10 / 10 | 0 | 0 | 0 |
| posthoc-dev-union-PP-085 | economy.gold | 10 / 10 | 0 | 0 | 0 |

Coverage counts accepted visible fields / all visible fields, correct/32 is not accepted precision, and no-accept precision is N/A. Hidden crops do not count as correct; legacy oracle-gated hidden rejections are not automatic visibility evidence. Fields are nested within only twelve sources, and all footage is historical and already seen. No test-set or modern-patch,VOD or production inference. Predictor latency is per crop including first call/model load if applicable; not E2E video speed. Consensus latency is summed single-crop calls, not speed measured for an assembled pipeline. No source pixels exported.
