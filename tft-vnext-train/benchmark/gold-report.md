# Historical screenshot development diagnostic

Known 12 historical stills; 36 exact reviewed crop fields of which 32 visible, four hidden. Formerly-unused subset is now development-only. No externally valid performance/training rights claim.

| Model | ROI changes | Visible correct / 32 | Visible wrong | Visible abstained | Coverage | Accepted precision (visible) | Hidden false accepts / 4 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| synthetic-sequence-gold-hybrid | 0 | 28 | 1 | 3 | 90.6% | 96.6% | 0 | 1.461 |
| synthetic-sequence-gold-agreement | 0 | 27 | 0 | 5 | 84.4% | 100.0% | 0 | 1.383 |

## Per-field visible counts

| Model | Field | Correct / visible | Wrong | Abstained | Hidden false accepts |
|---|---|---:|---:|---:|---:|
| synthetic-sequence-gold-hybrid | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| synthetic-sequence-gold-hybrid | lobby.level | 8 / 10 | 0 | 2 | 0 |
| synthetic-sequence-gold-hybrid | economy.gold | 9 / 10 | 1 | 0 | 0 |
| synthetic-sequence-gold-agreement | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| synthetic-sequence-gold-agreement | lobby.level | 8 / 10 | 0 | 2 | 0 |
| synthetic-sequence-gold-agreement | economy.gold | 8 / 10 | 0 | 2 | 0 |

Coverage counts accepted visible fields / all visible fields, correct/32 is not accepted precision, and no-accept precision is N/A. Hidden crops do not count as correct; legacy oracle-gated hidden rejections are not automatic visibility evidence. Fields are nested within only twelve sources, and all footage is historical and already seen. No test-set or modern-patch,VOD or production inference. Predictor latency is per crop including first call/model load if applicable; not E2E video speed. Consensus latency is summed single-crop calls, not speed measured for an assembled pipeline. No source pixels exported.
