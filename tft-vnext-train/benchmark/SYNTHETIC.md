# Synthetic metrics (separate from historical screenshot diagnosis)

Source metrics reported by their responsible agents, plus the explicitly labelled replay of the 600-case root-generated stress cohort. This script independently audits visible/hidden count arithmetic and hashes reports. Different synthetic generators, label mixes, seeds, fonts and background distributions are not directly comparable. Never describe these percentages as real TFT model accuracy.

| Model / slice | Correct / visible | Wrong visible | Abstained visible | Hidden false accepts / hidden | Precision including hidden |
|---|---:|---:|---:|---:|---:|
| sequence broad stage | 4086 / 4179 | 72 | 21 | 4 / 821 | 98.17% |
| sequence tiny stage | 3959 / 4675 | 144 | 572 | 5 / 1325 | 96.37% |
| sequence broad numeric | 4106 / 4229 | 86 | 37 | 7 / 771 | 97.79% |
| sequence tiny numeric | 3534 / 4683 | 98 | 1051 | 30 / 1317 | 96.50% |
| sequence broad strict stage | 4072 / 4179 | 33 | 74 | 0 / 821 | 99.20% |
| sequence broad strict numeric | 4060 / 4229 | 24 | 145 | 3 / 771 | 99.34% |
| sequence tiny strict stage | 3659 / 4675 | 26 | 990 | 0 / 1325 | 99.29% |
| sequence tiny strict numeric | 3036 / 4683 | 11 | 1636 | 9 / 1317 | 99.35% |
| gold-specific / gold_focus_heldout_font_test / gold_focus | 3810 / 4795 | 111 | 874 | 24 / 1205 | 96.58% |
| gold-specific / gold_focus_heldout_font_test / gold_focus_strict | 3372 / 4795 | 10 | 1413 | 10 / 1205 | 99.41% |
| gold-specific / gold_focus_heldout_font_test / frozen_tiny_numeric | 3515 / 4795 | 113 | 1167 | 66 / 1205 | 95.15% |
| gold-specific / gold_focus_heldout_font_test / fixed_agreement | 3427 / 4795 | 5 | 1363 | 13 / 1205 | 99.48% |
| gold-specific / fresh_original_mixed_renderer_heldout_font_test / gold_focus | 3402 / 4708 | 122 | 1184 | 46 / 1292 | 95.29% |
| gold-specific / fresh_original_mixed_renderer_heldout_font_test / gold_focus_strict | 2998 / 4708 | 12 | 1698 | 21 / 1292 | 98.91% |
| gold-specific / fresh_original_mixed_renderer_heldout_font_test / frozen_tiny_numeric | 3480 / 4708 | 102 | 1126 | 25 / 1292 | 96.48% |
| gold-specific / fresh_original_mixed_renderer_heldout_font_test / fixed_agreement | 3229 / 4708 | 13 | 1466 | 13 / 1292 | 99.20% |
| glyph-model / phase.round_raw | 72 / 240 | 1 | 167 | 0 / 80 | 98.63% |
| glyph-model / lobby.level | 41 / 240 | 0 | 199 | 0 / 80 | 100.00% |
| glyph-model / economy.gold | 0 / 240 | 0 | 240 | 0 / 80 | N/A |
| glyph-model-v2 / phase.round_raw | 22 / 240 | 2 | 216 | 0 / 80 | 91.67% |
| glyph-model-v2 / lobby.level | 43 / 240 | 0 | 197 | 0 / 80 | 100.00% |
| glyph-model-v2 / economy.gold | 33 / 240 | 0 | 207 | 0 / 80 | 100.00% |
| glyph-retrieval / phase.round_raw | 69 / 240 | 3 | 168 | 0 / 80 | 95.83% |
| glyph-retrieval / lobby.level | 81 / 240 | 1 | 158 | 0 / 80 | 98.78% |
| glyph-retrieval / economy.gold | 33 / 240 | 0 | 207 | 0 / 80 | 100.00% |
| PP-OCRv6 tiny 0.90 | 293 / 356 | 0 | 63 | 2 / 94 | 99.32% |
| PP-OCRv6 medium 0.50 | 174 / 186 | 0 | 12 | 0 / 39 | 100.00% |
| fresh generated fusion / tiny | 349 / 464 | 18 | 97 | 7 / 136 | 93.32% |
| fresh generated fusion / pp90 | 179 / 464 | 0 | 285 | 0 / 136 | 100.00% |
| fresh generated fusion / union | 366 / 464 | 15 | 83 | 7 / 136 | 94.33% |
| fresh generated fusion / agreement | 159 / 464 | 0 | 305 | 0 / 136 | 100.00% |
| fresh generated fusion / selected | 161 / 464 | 0 | 303 | 0 / 136 | 100.00% |
| replayed strict fusion / agreement | 141 / 464 | 0 | 323 | 0 / 136 | 100.00% |
| replayed strict fusion / base | 349 / 464 | 18 | 97 | 7 / 136 | 93.32% |
| replayed strict fusion / pp90 | 179 / 464 | 0 | 285 | 0 / 136 | 100.00% |
| replayed strict fusion / strict | 301 / 464 | 5 | 158 | 0 / 136 | 98.37% |
| replayed strict fusion / union | 338 / 464 | 4 | 122 | 0 / 136 | 98.83% |
