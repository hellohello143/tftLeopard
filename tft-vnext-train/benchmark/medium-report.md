# Historical screenshot development diagnostic

Known 12 historical stills; 36 exact reviewed crop fields of which 32 visible, four hidden. Formerly-unused subset is now development-only. No externally valid performance/training rights claim.

| Model | ROI changes | Visible correct / 32 | Visible wrong | Visible abstained | Coverage | Accepted precision (visible) | Hidden false accepts / 4 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pretrained-PP-OCRv6-medium-synth-gate-050 | 0 | 24 | 0 | 8 | 75.0% | 100.0% | 0 | 627.584 |
| medium-pp085-agreement | 0 | 20 | 0 | 12 | 62.5% | 100.0% | 0 | 659.209 |
| medium-pp085-union | 0 | 26 | 0 | 6 | 81.2% | 100.0% | 0 | 659.209 |
| medium-pp090-agreement | 0 | 10 | 0 | 22 | 31.2% | 100.0% | 0 | 650.578 |
| medium-pp090-union | 0 | 25 | 0 | 7 | 78.1% | 100.0% | 0 | 650.578 |
| medium-tinyseq-agreement | 0 | 19 | 0 | 13 | 59.4% | 100.0% | 0 | 628.262 |
| medium-tinyseq-pp085-agreement | 0 | 24 | 0 | 8 | 75.0% | 100.0% | 0 | 660.035 |
| medium-tinyseq-pp085-anchor_veto | 0 | 25 | 0 | 7 | 78.1% | 100.0% | 0 | 660.035 |
| medium-tinyseq-pp085-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 660.035 |
| medium-tinyseq-pp090-agreement | 0 | 22 | 0 | 10 | 68.8% | 100.0% | 0 | 651.256 |
| medium-tinyseq-pp090-anchor_veto | 0 | 24 | 0 | 8 | 75.0% | 100.0% | 0 | 651.256 |
| medium-tinyseq-pp090-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 651.256 |
| medium-tinyseq-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 628.262 |

## Per-field visible counts

| Model | Field | Correct / visible | Wrong | Abstained | Hidden false accepts |
|---|---|---:|---:|---:|---:|
| pretrained-PP-OCRv6-medium-synth-gate-050 | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| pretrained-PP-OCRv6-medium-synth-gate-050 | lobby.level | 10 / 10 | 0 | 0 | 0 |
| pretrained-PP-OCRv6-medium-synth-gate-050 | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-pp085-agreement | phase.round_raw | 1 / 12 | 0 | 11 | 0 |
| medium-pp085-agreement | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-pp085-agreement | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-pp085-union | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| medium-pp085-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-pp085-union | economy.gold | 10 / 10 | 0 | 0 | 0 |
| medium-pp090-agreement | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| medium-pp090-agreement | lobby.level | 2 / 10 | 0 | 8 | 0 |
| medium-pp090-agreement | economy.gold | 8 / 10 | 0 | 2 | 0 |
| medium-pp090-union | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| medium-pp090-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-pp090-union | economy.gold | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-agreement | phase.round_raw | 4 / 12 | 0 | 8 | 0 |
| medium-tinyseq-agreement | lobby.level | 8 / 10 | 0 | 2 | 0 |
| medium-tinyseq-agreement | economy.gold | 7 / 10 | 0 | 3 | 0 |
| medium-tinyseq-pp085-agreement | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| medium-tinyseq-pp085-agreement | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp085-agreement | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp085-anchor_veto | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| medium-tinyseq-pp085-anchor_veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp085-anchor_veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp085-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| medium-tinyseq-pp085-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp085-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp090-agreement | phase.round_raw | 4 / 12 | 0 | 8 | 0 |
| medium-tinyseq-pp090-agreement | lobby.level | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp090-agreement | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp090-anchor_veto | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| medium-tinyseq-pp090-anchor_veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp090-anchor_veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp090-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| medium-tinyseq-pp090-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp090-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| medium-tinyseq-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-union | economy.gold | 9 / 10 | 0 | 1 | 0 |

Coverage counts accepted visible fields / all visible fields, correct/32 is not accepted precision, and no-accept precision is N/A. Hidden crops do not count as correct; legacy oracle-gated hidden rejections are not automatic visibility evidence. Fields are nested within only twelve sources, and all footage is historical and already seen. No test-set or modern-patch,VOD or production inference. Predictor latency is per crop including first call/model load if applicable; not E2E video speed. Consensus latency is summed single-crop calls, not speed measured for an assembled pipeline. No source pixels exported.
