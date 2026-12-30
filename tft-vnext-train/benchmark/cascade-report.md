# Historical screenshot development diagnostic

Known 12 historical stills; 36 exact reviewed crop fields of which 32 visible, four hidden. Formerly-unused subset is now development-only. No externally valid performance/training rights claim.

| Model | ROI changes | Visible correct / 32 | Visible wrong | Visible abstained | Coverage | Accepted precision (visible) | Hidden false accepts / 4 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| posthoc-dev-cascade-PP-090 | 0 | 23 | 0 | 9 | 71.9% | 100.0% | 0 | 1981.487 |
| posthoc-dev-cascade-PP-085 | 0 | 29 | 0 | 3 | 90.6% | 100.0% | 0 | 34.164 |

## Per-field visible counts

| Model | Field | Correct / visible | Wrong | Abstained | Hidden false accepts |
|---|---|---:|---:|---:|---:|
| posthoc-dev-cascade-PP-090 | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| posthoc-dev-cascade-PP-090 | lobby.level | 7 / 10 | 0 | 3 | 0 |
| posthoc-dev-cascade-PP-090 | economy.gold | 9 / 10 | 0 | 1 | 0 |
| posthoc-dev-cascade-PP-085 | phase.round_raw | 9 / 12 | 0 | 3 | 0 |
| posthoc-dev-cascade-PP-085 | lobby.level | 10 / 10 | 0 | 0 | 0 |
| posthoc-dev-cascade-PP-085 | economy.gold | 10 / 10 | 0 | 0 | 0 |

Coverage counts accepted visible fields / all visible fields, correct/32 is not accepted precision, and no-accept precision is N/A. Hidden crops do not count as correct; legacy oracle-gated hidden rejections are not automatic visibility evidence. Fields are nested within only twelve sources, and all footage is historical and already seen. No test-set or modern-patch,VOD or production inference. Predictor latency is per crop including first call/model load if applicable; not E2E video speed. Consensus latency is summed single-crop calls, not speed measured for an assembled pipeline. No source pixels exported.
