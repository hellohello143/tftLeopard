# Historical screenshot development diagnostic

Known 12 historical stills; 36 exact reviewed crop fields of which 32 visible, four hidden. Formerly-unused subset is now development-only. No externally valid performance/training rights claim.

| Model | ROI changes | Visible correct / 32 | Visible wrong | Visible abstained | Coverage | Accepted precision (visible) | Hidden false accepts / 4 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| synthetic-sequence-tiny | 0 | 27 | 1 | 4 | 87.5% | 96.4% | 0 | 1.119 |
| tiny-pp085-anchor_veto | 0 | 21 | 0 | 11 | 65.6% | 100.0% | 0 | 24.55 |
| tiny-pp085-two_votes | 0 | 18 | 0 | 14 | 56.2% | 100.0% | 0 | 24.55 |
| tiny-pp085-union | 0 | 30 | 0 | 2 | 93.8% | 100.0% | 0 | 24.55 |
| tiny-pp090-anchor_veto | 0 | 10 | 0 | 22 | 31.2% | 100.0% | 0 | 25.485 |
| tiny-pp090-two_votes | 0 | 8 | 0 | 24 | 25.0% | 100.0% | 0 | 25.485 |
| tiny-pp090-union | 0 | 29 | 0 | 3 | 90.6% | 100.0% | 0 | 25.485 |
| tiny-tuned-anchor_veto | 0 | 18 | 0 | 14 | 56.2% | 100.0% | 0 | 891.748 |
| tiny-tuned-two_votes | 0 | 14 | 0 | 18 | 43.8% | 100.0% | 0 | 891.748 |
| tiny-tuned-union | 0 | 31 | 1 | 0 | 100.0% | 96.9% | 0 | 891.748 |
| triple-pp085-pp085-anchor-veto | 0 | 27 | 0 | 5 | 84.4% | 100.0% | 0 | 918.244 |
| triple-pp085-tuned-anchor-veto | 0 | 28 | 0 | 4 | 87.5% | 100.0% | 0 | 918.244 |
| triple-pp085-two_votes | 0 | 27 | 0 | 5 | 84.4% | 100.0% | 0 | 918.244 |
| triple-pp085-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 918.244 |
| triple-pp090-pp090-anchor-veto | 0 | 20 | 0 | 12 | 62.5% | 100.0% | 0 | 913.902 |
| triple-pp090-tuned-anchor-veto | 0 | 22 | 0 | 10 | 68.8% | 100.0% | 0 | 913.902 |
| triple-pp090-two_votes | 0 | 20 | 0 | 12 | 62.5% | 100.0% | 0 | 913.902 |
| triple-pp090-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 913.902 |

## Per-field visible counts

| Model | Field | Correct / visible | Wrong | Abstained | Hidden false accepts |
|---|---|---:|---:|---:|---:|
| synthetic-sequence-tiny | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| synthetic-sequence-tiny | lobby.level | 8 / 10 | 0 | 2 | 0 |
| synthetic-sequence-tiny | economy.gold | 8 / 10 | 1 | 1 | 0 |
| tiny-pp085-anchor_veto | phase.round_raw | 2 / 12 | 0 | 10 | 0 |
| tiny-pp085-anchor_veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| tiny-pp085-anchor_veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| tiny-pp085-two_votes | phase.round_raw | 2 / 12 | 0 | 10 | 0 |
| tiny-pp085-two_votes | lobby.level | 8 / 10 | 0 | 2 | 0 |
| tiny-pp085-two_votes | economy.gold | 8 / 10 | 0 | 2 | 0 |
| tiny-pp085-union | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| tiny-pp085-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| tiny-pp085-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| tiny-pp090-anchor_veto | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| tiny-pp090-anchor_veto | lobby.level | 2 / 10 | 0 | 8 | 0 |
| tiny-pp090-anchor_veto | economy.gold | 8 / 10 | 0 | 2 | 0 |
| tiny-pp090-two_votes | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| tiny-pp090-two_votes | lobby.level | 1 / 10 | 0 | 9 | 0 |
| tiny-pp090-two_votes | economy.gold | 7 / 10 | 0 | 3 | 0 |
| tiny-pp090-union | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| tiny-pp090-union | lobby.level | 9 / 10 | 0 | 1 | 0 |
| tiny-pp090-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| tiny-tuned-anchor_veto | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| tiny-tuned-anchor_veto | lobby.level | 7 / 10 | 0 | 3 | 0 |
| tiny-tuned-anchor_veto | economy.gold | 4 / 10 | 0 | 6 | 0 |
| tiny-tuned-two_votes | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| tiny-tuned-two_votes | lobby.level | 5 / 10 | 0 | 5 | 0 |
| tiny-tuned-two_votes | economy.gold | 3 / 10 | 0 | 7 | 0 |
| tiny-tuned-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| tiny-tuned-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| tiny-tuned-union | economy.gold | 9 / 10 | 1 | 0 | 0 |
| triple-pp085-pp085-anchor-veto | phase.round_raw | 8 / 12 | 0 | 4 | 0 |
| triple-pp085-pp085-anchor-veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp085-pp085-anchor-veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| triple-pp085-tuned-anchor-veto | phase.round_raw | 9 / 12 | 0 | 3 | 0 |
| triple-pp085-tuned-anchor-veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp085-tuned-anchor-veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| triple-pp085-two_votes | phase.round_raw | 8 / 12 | 0 | 4 | 0 |
| triple-pp085-two_votes | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp085-two_votes | economy.gold | 9 / 10 | 0 | 1 | 0 |
| triple-pp085-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| triple-pp085-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp085-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| triple-pp090-pp090-anchor-veto | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| triple-pp090-pp090-anchor-veto | lobby.level | 6 / 10 | 0 | 4 | 0 |
| triple-pp090-pp090-anchor-veto | economy.gold | 8 / 10 | 0 | 2 | 0 |
| triple-pp090-tuned-anchor-veto | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| triple-pp090-tuned-anchor-veto | lobby.level | 7 / 10 | 0 | 3 | 0 |
| triple-pp090-tuned-anchor-veto | economy.gold | 8 / 10 | 0 | 2 | 0 |
| triple-pp090-two_votes | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| triple-pp090-two_votes | lobby.level | 6 / 10 | 0 | 4 | 0 |
| triple-pp090-two_votes | economy.gold | 8 / 10 | 0 | 2 | 0 |
| triple-pp090-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| triple-pp090-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp090-union | economy.gold | 9 / 10 | 0 | 1 | 0 |

Coverage counts accepted visible fields / all visible fields, correct/32 is not accepted precision, and no-accept precision is N/A. Hidden crops do not count as correct; legacy oracle-gated hidden rejections are not automatic visibility evidence. Fields are nested within only twelve sources, and all footage is historical and already seen. No test-set or modern-patch,VOD or production inference. Predictor latency is per crop including first call/model load if applicable; not E2E video speed. Consensus latency is summed single-crop calls, not speed measured for an assembled pipeline. No source pixels exported.
