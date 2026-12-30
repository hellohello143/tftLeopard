# Historical screenshot development diagnostic

Known 12 historical stills; 36 exact reviewed crop fields of which 32 visible, four hidden. Formerly-unused subset is now development-only. No externally valid performance/training rights claim.

| Model | ROI changes | Visible correct / 32 | Visible wrong | Visible abstained | Coverage | Accepted precision (visible) | Hidden false accepts / 4 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| archived-original | 0 | 2 | 0 | 30 | 6.2% | 100.0% | manual gate (not tested) | N/A |
| rerun-original | 0 | 2 | 0 | 30 | 6.2% | 100.0% | 0 | 166.313 |
| archived-ensemble | 10 | 11 | 0 | 21 | 34.4% | 100.0% | manual gate (not tested) | N/A |
| archived-tuned-combination | 10 | 18 | 0 | 14 | 56.2% | 100.0% | manual gate (not tested) | N/A |
| rerun-dev-tuned | 0 | 18 | 0 | 14 | 56.2% | 100.0% | 0 | 890.693 |
| synthetic-glyph-v1 | 0 | 0 | 0 | 32 | 0.0% | N/A | 0 | 24.652 |
| synthetic-sequence-v1 | 0 | 26 | 6 | 0 | 100.0% | 81.2% | 0 | 0.936 |
| synthetic-sequence-dev-reader-agreement | 0 | 15 | 0 | 17 | 46.9% | 100.0% | 0 | 1027.83 |
| anchor_veto | 0 | 15 | 0 | 17 | 46.9% | 100.0% | 0 | 913.394 |
| lenient_union | 0 | 26 | 3 | 3 | 90.6% | 89.7% | 0 | 913.394 |
| strict-two-model-consensus | 0 | 0 | 0 | 32 | 0.0% | N/A | 0 | 26.961 |

## Per-field visible counts

| Model | Field | Correct / visible | Wrong | Abstained | Hidden false accepts |
|---|---|---:|---:|---:|---:|
| archived-original | phase.round_raw | 0 / 12 | 0 | 12 | manual gate |
| archived-original | lobby.level | 0 / 10 | 0 | 10 | manual gate |
| archived-original | economy.gold | 2 / 10 | 0 | 8 | manual gate |
| rerun-original | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| rerun-original | lobby.level | 0 / 10 | 0 | 10 | 0 |
| rerun-original | economy.gold | 2 / 10 | 0 | 8 | 0 |
| archived-ensemble | phase.round_raw | 0 / 12 | 0 | 12 | manual gate |
| archived-ensemble | lobby.level | 7 / 10 | 0 | 3 | manual gate |
| archived-ensemble | economy.gold | 4 / 10 | 0 | 6 | manual gate |
| archived-tuned-combination | phase.round_raw | 7 / 12 | 0 | 5 | manual gate |
| archived-tuned-combination | lobby.level | 7 / 10 | 0 | 3 | manual gate |
| archived-tuned-combination | economy.gold | 4 / 10 | 0 | 6 | manual gate |
| rerun-dev-tuned | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| rerun-dev-tuned | lobby.level | 7 / 10 | 0 | 3 | 0 |
| rerun-dev-tuned | economy.gold | 4 / 10 | 0 | 6 | 0 |
| synthetic-glyph-v1 | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| synthetic-glyph-v1 | lobby.level | 0 / 10 | 0 | 10 | 0 |
| synthetic-glyph-v1 | economy.gold | 0 / 10 | 0 | 10 | 0 |
| synthetic-sequence-v1 | phase.round_raw | 10 / 12 | 2 | 0 | 0 |
| synthetic-sequence-v1 | lobby.level | 9 / 10 | 1 | 0 | 0 |
| synthetic-sequence-v1 | economy.gold | 7 / 10 | 3 | 0 | 0 |
| synthetic-sequence-dev-reader-agreement | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| synthetic-sequence-dev-reader-agreement | lobby.level | 6 / 10 | 0 | 4 | 0 |
| synthetic-sequence-dev-reader-agreement | economy.gold | 4 / 10 | 0 | 6 | 0 |
| anchor_veto | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| anchor_veto | lobby.level | 6 / 10 | 0 | 4 | 0 |
| anchor_veto | economy.gold | 4 / 10 | 0 | 6 | 0 |
| lenient_union | phase.round_raw | 10 / 12 | 0 | 2 | 0 |
| lenient_union | lobby.level | 9 / 10 | 0 | 1 | 0 |
| lenient_union | economy.gold | 7 / 10 | 3 | 0 | 0 |
| strict-two-model-consensus | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| strict-two-model-consensus | lobby.level | 0 / 10 | 0 | 10 | 0 |
| strict-two-model-consensus | economy.gold | 0 / 10 | 0 | 10 | 0 |

Coverage counts accepted visible fields / all visible fields, correct/32 is not accepted precision, and no-accept precision is N/A. Hidden crops do not count as correct; legacy oracle-gated hidden rejections are not automatic visibility evidence. Fields are nested within only twelve sources, and all footage is historical and already seen. No test-set or modern-patch,VOD or production inference. Predictor latency is per crop including first call/model load if applicable; not E2E video speed. Consensus latency is summed single-crop calls, not speed measured for an assembled pipeline. No source pixels exported.
