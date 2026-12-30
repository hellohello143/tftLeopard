# Synthetic metrics (separate from historical screenshot diagnosis)

Source metrics reported by their responsible agents. This script independently audits visible/hidden count arithmetic and hashes reports. Different synthetic generators, label mixes, seeds, fonts and background distributions are not directly comparable. Never describe these percentages as real TFT model accuracy.

| Model / slice | Correct / visible | Wrong visible | Abstained visible | Hidden false accepts / hidden | Precision including hidden |
|---|---:|---:|---:|---:|---:|
| sequence broad stage | 4086 / 4179 | 72 | 21 | 4 / 821 | 98.17% |
| sequence tiny stage | 3959 / 4675 | 144 | 572 | 5 / 1325 | 96.37% |
| sequence broad numeric | 4106 / 4229 | 86 | 37 | 7 / 771 | 97.79% |
| sequence tiny numeric | 3534 / 4683 | 98 | 1051 | 30 / 1317 | 96.50% |
| glyph-model / phase.round_raw | 72 / 240 | 1 | 167 | 0 / 80 | 98.63% |
| glyph-model / lobby.level | 41 / 240 | 0 | 199 | 0 / 80 | 100.00% |
| glyph-model / economy.gold | 0 / 240 | 0 | 240 | 0 / 80 | N/A |
| glyph-model-v2 / phase.round_raw | 22 / 240 | 2 | 216 | 0 / 80 | 91.67% |
| glyph-model-v2 / lobby.level | 43 / 240 | 0 | 197 | 0 / 80 | 100.00% |
| glyph-model-v2 / economy.gold | 33 / 240 | 0 | 207 | 0 / 80 | 100.00% |
| PP-OCRv6 tiny 0.90 | 293 / 356 | 0 | 63 | 2 / 94 | 99.32% |
